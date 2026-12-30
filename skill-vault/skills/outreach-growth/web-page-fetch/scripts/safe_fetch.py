#!/usr/bin/env python3
"""Fetch ONE URL over plain HTTP(S) with SSRF and size guards; body goes to a FILE, never to stdout.

Guards: http/https only, no userinfo, DNS resolved and every address must be public (loopback, private,
link-local, multicast, reserved, unspecified and cloud-metadata ranges are refused), the connection is made
to the validated IP (no DNS rebinding gap), every redirect hop is re-validated (max 5), ambient proxy
variables are ignored, TLS is always verified, body and time are capped, gzip is bounded.
Prints one JSON summary line including a failure classification (see references/ladder.md) and the result
contract: provenance (live | snapshot), trust (origin | archive) and, for an archive copy, the archive's own
snapshot_timestamp. An archive copy is never reported as the live page.

Usage:
  python3 safe_fetch.py URL --out page.html [--max-bytes 5000000] [--timeout 20] [--user-agent STR]
  python3 safe_fetch.py URL --check          # validate the URL and its DNS answer only, no request
  python3 safe_fetch.py URL --out f --allow-private   # ONLY for an explicitly authorized intranet/localhost task
  python3 safe_fetch.py URL --out f --wayback         # public Internet Archive copy; only when the user asks for it
Exit codes: 0 fetched and looks like real content, 1 fetched but classified as a failure page,
2 refused or usage error (policy), 3 network error or timeout.
Requirements: Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
import zlib
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

DEFAULT_UA = "agentic-fetch/1.0 (+read-only; honors robots.txt on crawls)"
MAX_REDIRECTS = 5
TEXT_TYPES = ("text/", "application/json", "application/xml", "application/xhtml+xml",
              "application/atom+xml", "application/rss+xml", "application/ld+json")
SIGNATURES = {".pdf": b"%PDF", ".png": b"\x89PNG", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".gif": b"GIF8",
              ".zip": b"PK"}
ARCHIVE_HOSTS = ("web.archive.org", "archive.org")
SMALL_BODY = 3000
INTERSTITIAL_TITLES = ("<title>google search</title>",)
METADATA_HOSTS = {"169.254.169.254", "metadata.google.internal", "100.100.100.200", "fd00:ec2::254"}


class Refused(Exception):
    pass


def ip_is_public(ip: ipaddress._BaseAddress) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not (ip.is_multicast or ip.is_unspecified or ip.is_loopback or ip.is_link_local
                                 or ip.is_private or ip.is_reserved) and str(ip) not in METADATA_HOSTS


def validate(url: str, allow_private: bool) -> tuple[str, str, int, str, list[str]]:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise Refused(f"scheme not allowed: {parts.scheme or '(none)'}")
    if parts.username or parts.password:
        raise Refused("credentials in URL are refused")
    host = parts.hostname
    if not host:
        raise Refused("missing host")
    if host.lower() in METADATA_HOSTS:
        raise Refused("metadata host refused")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host.encode("idna").decode(), port, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError) as exc:
        raise Refused(f"DNS failure: {exc}") from exc
    addrs = []
    for fam, _, _, _, sa in infos:
        ip = ipaddress.ip_address(sa[0].split("%")[0])
        if not allow_private and not ip_is_public(ip):
            raise Refused(f"non-public address refused: {ip}")
        addrs.append(str(ip))
    if not addrs:
        raise Refused("no addresses")
    path = (parts.path or "/") + (("?" + parts.query) if parts.query else "")
    return parts.scheme, host, port, path, addrs


class PinnedConn(http.client.HTTPConnection):
    """Connect to a pre-validated IP; TLS still verifies the original hostname."""

    def __init__(self, scheme: str, host: str, port: int, ip: str, timeout: float):
        super().__init__(host, port, timeout=timeout)
        self._scheme, self._ip = scheme, ip

    def connect(self):
        sock = socket.create_connection((self._ip, self.port), self.timeout)
        if self._scheme == "https":
            ctx = ssl.create_default_context()
            sock = ctx.wrap_socket(sock, server_hostname=self.host)
        self.sock = sock


def classify(status: int, ctype: str, body: bytes, headers: dict) -> tuple[str, str]:
    """Return (class, detail). Classes: ok, rate-limit, challenge, captcha, login-wall, paywall, not-found,
    http-error, html-error-page, dead-end, empty-shell."""
    low = body[:60000].decode("utf-8", "ignore").lower()
    if status == 429:
        return "rate-limit", f"Retry-After={headers.get('retry-after', '?')}"
    if status in (401,):
        return "login-wall", "HTTP 401"
    if status == 404 or status == 410:
        return "not-found", f"HTTP {status}"
    if status in (403, 503) and any(k in low for k in ("just a moment", "checking your browser", "cf-chl", "attention required", "ddos protection")):
        return "challenge", f"HTTP {status} challenge page"
    if status == 403:
        return "http-error", "HTTP 403 (access boundary: report, do not bypass)"
    if status >= 400:
        return "http-error", f"HTTP {status}"
    if any(k in low for k in ("verify you are human", "prove you're not a robot", "g-recaptcha", "h-captcha", "cf-turnstile")):
        return "captcha", "captcha markers"
    if any(k in low for k in ("just a moment...", "checking your browser before", "cf-chl-bypass")):
        return "challenge", "challenge markers"
    if any(k in low for k in ("subscribe to continue", "subscription required", "sign up to read", "article limit reached", "you've reached your limit")):
        return "paywall", "paywall phrases"
    if any(k in low for k in ("sign in to continue", "log in to continue", "login required")) and len(low) < 8000:
        return "login-wall", "login phrases on a short page"
    is_html = "html" in ctype or body[:5].lower() in (b"<!doc", b"<html")
    if is_html and len(body) < SMALL_BODY and any(k in low for k in ("http-equiv=\"refresh\"", "location.replace", "window.location")):
        return "dead-end", "tiny redirect stub (meta refresh or script redirect), not content"
    if any(t in low for t in INTERSTITIAL_TITLES):
        return "dead-end", "search-engine front page returned instead of the page"
    if "html" in ctype or body[:5].lower() in (b"<!doc", b"<html"):
        text = re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", low)
        words = len(text.split())
        if body[:5].lower() in (b"<!doc", b"<html") and not ctype:
            return "html-error-page", "HTML body without content type"
        if words < 50 or re.search(r'<div id="(root|app|__next)"></div>', low):
            return "empty-shell", f"about {words} visible words; likely client-rendered (escalate to rendering)"
    return "ok", ""


def fetch(url: str, args) -> dict:
    chain = []
    cur = url
    deadline = time.monotonic() + args.timeout * 2
    for _ in range(MAX_REDIRECTS + 1):
        scheme, host, port, path, addrs = validate(cur, args.allow_private)
        conn = PinnedConn(scheme, host, port, addrs[0], args.timeout)
        try:
            conn.request("GET", path, headers={"Host": host if port in (80, 443) else f"{host}:{port}",
                                               "User-Agent": args.user_agent, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.5",
                                               "Accept-Encoding": "identity", "Connection": "close"})
            resp = conn.getresponse()
            status = resp.status
            headers = {k.lower(): v for k, v in resp.getheaders()}
            chain.append({"url": cur, "status": status})
            if status in (301, 302, 303, 307, 308) and headers.get("location"):
                cur = urljoin(cur, headers["location"])
                continue
            ctype = headers.get("content-type", "").split(";")[0].strip().lower()
            clen = headers.get("content-length")
            if clen and clen.isdigit() and int(clen) > args.max_bytes:
                raise Refused(f"Content-Length {clen} exceeds limit {args.max_bytes}")
            body = bytearray()
            while True:
                if time.monotonic() > deadline:
                    raise TimeoutError("total time limit exceeded")
                chunk = resp.read(65536)
                if not chunk:
                    break
                body += chunk
                if len(body) > args.max_bytes:
                    raise Refused(f"body exceeds limit {args.max_bytes}")
            data = bytes(body)
            enc = headers.get("content-encoding", "").lower()
            if enc in ("gzip", "deflate"):
                d = zlib.decompressobj(16 + zlib.MAX_WBITS if enc == "gzip" else zlib.MAX_WBITS)
                data = d.decompress(data, args.max_bytes + 1)
                if len(data) > args.max_bytes:
                    raise Refused("decompressed body exceeds limit")
            return {"requested_url": url, "final_url": cur, "status": status, "content_type": ctype, "redirect_chain": chain,
                    "headers": headers, "body": data}
        finally:
            conn.close()
    raise Refused("too many redirects")


def archive_meta(final_url: str) -> dict:
    """Result contract: provenance, trust and the archive's own timestamp when the body is an archive copy."""
    parts = urlsplit(final_url)
    host = (parts.hostname or "").lower()
    if host in ARCHIVE_HOSTS:
        m = re.match(r"^/web/(\d{4,14})(?:[a-z_]{2,3})?/", parts.path)
        return {"provenance": "snapshot", "trust": "archive", "snapshot_timestamp": m.group(1) if m else None}
    return {"provenance": "live", "trust": "origin", "snapshot_timestamp": None}


def resolve_wayback(url: str, args) -> str:
    """Ask the public Internet Archive availability API for the closest snapshot of URL (opt-in, one request)."""
    class A:  # always strict: no private addresses, small body
        timeout, max_bytes, user_agent, allow_private = args.timeout, 1_000_000, args.user_agent, False
    r = fetch("https://archive.org/wayback/available?url=" + quote(url, safe=""), A)
    if r["status"] != 200:
        raise Refused(f"archive lookup failed: HTTP {r['status']}")
    try:
        snap = json.loads(r["body"].decode("utf-8", "ignore"))["archived_snapshots"]["closest"]
        snap_url, avail = snap["url"], snap.get("available", False)
    except (KeyError, ValueError, TypeError):
        raise Refused("no archive snapshot available")
    host = (urlsplit(snap_url).hostname or "").lower()
    if not avail or host not in ARCHIVE_HOSTS:
        raise Refused("no archive snapshot available")
    return snap_url.replace("http://", "https://", 1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--check", action="store_true", help="validate URL and DNS only")
    ap.add_argument("--max-bytes", type=int, default=5_000_000)
    ap.add_argument("--timeout", type=float, default=20.0)
    ap.add_argument("--user-agent", default=DEFAULT_UA)
    ap.add_argument("--allow-private", action="store_true", help="authorized intranet or localhost task only")
    ap.add_argument("--wayback", action="store_true", help="fetch the closest public Internet Archive copy instead of the live page (only when the user asks)")
    ap.add_argument("--allow-binary", action="store_true", help="accept non-text content types (written to --out, signature checked)")
    args = ap.parse_args()
    try:
        if args.check:
            _, host, port, _, addrs = validate(args.url, args.allow_private)
            print(json.dumps({"ok": True, "host": host, "port": port, "addresses": addrs}))
            return 0
        if not args.out:
            ap.error("--out is required (the body is never printed)")
        target = resolve_wayback(args.url, args) if args.wayback else args.url
        r = fetch(target, args)
    except Refused as exc:
        print(json.dumps({"ok": False, "refused": str(exc)}), file=sys.stderr)
        return 2
    except (OSError, TimeoutError, ssl.SSLError, http.client.HTTPException) as exc:
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        return 3
    ctype, body = r["content_type"], r["body"]
    is_text = ctype == "" or ctype.startswith(TEXT_TYPES)
    if not is_text and not args.allow_binary:
        print(json.dumps({"ok": False, "refused": f"content type {ctype} needs --allow-binary"}), file=sys.stderr)
        return 2
    sig_ok = None
    if not is_text:
        ext = args.out.suffix.lower()
        sig_ok = body.startswith(SIGNATURES[ext]) if ext in SIGNATURES else None
    cls, detail = classify(r["status"], ctype, body, r["headers"]) if is_text else ("ok", "")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(body)
    summary = {"ok": cls == "ok", "class": cls, "detail": detail, "status": r["status"], "final_url": r["final_url"],
               "content_type": ctype, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "out": str(args.out),
               "redirects": len(r["redirect_chain"]) - 1, "signature_ok": sig_ok, **archive_meta(r["final_url"])}
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if cls == "ok" and sig_ok is not False else 1


if __name__ == "__main__":
    sys.exit(main())
