#!/usr/bin/env python3
"""Minimal SSRF-guarded fetcher (stdlib only), shared by verify_backlinks.py and nap_check.py.

Blocks non-http(s) schemes and any host that resolves to a non-public address
(loopback, private, link-local, reserved), re-checking every redirect hop.
Residual risk: DNS can change between the check and the connection (rebinding);
run audits from a network without access to internal services.

Self-test: python3 safe_fetch.py http://127.0.0.1/   (prints a Blocked error)
"""
import ipaddress
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "offsite-seo-authority/1.0 (read-only audit)"
MAX_BYTES = 2_000_000


class Blocked(Exception):
    pass


def check_url(url, allow_private=False):
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise Blocked("only http(s) URLs with a host are allowed")
    if allow_private:
        return
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except socket.gaierror as e:
        raise Blocked("dns: %s" % e)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise Blocked("host resolves to non-public address %s" % ip)


class _Redirects(urllib.request.HTTPRedirectHandler):
    max_redirections = 5

    def __init__(self, allow_private):
        self.allow_private = allow_private

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            check_url(newurl, self.allow_private)
        except Blocked as e:
            raise urllib.error.URLError("redirect blocked: %s" % e)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, method="GET", timeout=20, allow_private=False):
    """Return {status, final_url, content_type, text, error}. Never raises."""
    out = {"status": None, "final_url": url, "content_type": "", "text": "", "error": None}
    try:
        check_url(url, allow_private)
    except Blocked as e:
        out["error"] = "blocked: %s" % e
        return out
    opener = urllib.request.build_opener(_Redirects(allow_private))
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.5"})
    try:
        resp = opener.open(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        resp = e
    except (urllib.error.URLError, socket.timeout, OSError, ValueError) as e:
        out["error"] = "network: %s" % e
        return out
    try:
        out["status"] = resp.getcode()
        out["final_url"] = resp.geturl()
        out["content_type"] = resp.headers.get("Content-Type", "")
        if method != "HEAD":
            raw = resp.read(MAX_BYTES)
            charset = resp.headers.get_content_charset() or "utf-8"
            out["text"] = raw.decode(charset, errors="replace")
    except Exception as e:  # incomplete read etc.
        out["error"] = "read: %s" % e
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(fetch(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1/"), indent=2))
