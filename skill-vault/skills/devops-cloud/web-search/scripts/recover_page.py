#!/usr/bin/env python3
"""Recover an unreachable public page (403/429, WAF challenge, dead link) without bypassing anything.

    python3 recover_page.py URL [--json] [--out FILE] [--timeout N]   # public web archive snapshot
    python3 recover_page.py URL --pivot [--json] [--timeout N]        # same-host feeds, sitemap, JSON variant

Default route: the Internet Archive Wayback "available" API, then its newest-snapshot
redirect form. The body is validated before it counts as recovered: byte floor,
interstitial titles ("Just a moment", "Access denied", ...) and meta-refresh / JS
redirect stubs that point back at the original host. A recovered copy carries
provenance "snapshot" plus its timestamp; cite it as archived on that date.

--pivot lists alternatives on the same host (feed paths, sitemap, robots.txt sitemap
lines, a .json variant of the URL) with their HTTP status and content type.

Deliberately NOT included: CAPTCHA or bot-challenge solving, paywall or login bypass,
user-submitted archive mirrors used to get around paywalls, proxy relays, spoofed
browser identities. If nothing works, report the page as unreadable.

Standard library only. Exit codes: 0 recovered / candidates found, 1 nothing worked,
2 bad invocation.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "web-search-skill/1.0 (page recovery; +stdlib urllib)"
MAX_BYTES = 15 * 1024 * 1024
MIN_BODY_BYTES = 3072
INTERSTITIAL_TITLES = (
    "just a moment",
    "redirecting",
    "attention required",
    "access denied",
    "are you a robot",
    "one more step",
    "verify you are human",
)
REDIRECT_STUB_RE = re.compile(r'http-equiv=["\']?refresh|window\.location|location\.replace', re.IGNORECASE)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
PIVOT_PATHS = ("/feed", "/rss.xml", "/atom.xml", "/index.xml", "/feed.json", "/sitemap.xml", "/sitemap_index.xml")


def _fetch(url: str, timeout: int) -> tuple[int, bytes, str, str]:
    """GET without cookies or auth headers. Returns status, body, final URL, content type."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(MAX_BYTES), resp.geturl(), resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        body = b""
        try:
            body = exc.read(65536) if exc.fp else b""
        except OSError:
            pass
        return exc.code, body, exc.geturl() or url, ""
    except (urllib.error.URLError, OSError, ValueError):
        return 0, b"", url, ""


def _page_title(body: bytes) -> str:
    m = TITLE_RE.search(body[:65536].decode("utf-8", "replace"))
    return re.sub(r"\s+", " ", m.group(1)).strip().lower() if m else ""


def validate(body: bytes, target_url: str, floor: int = MIN_BODY_BYTES) -> str | None:
    """Return a rejection reason, or None when the body looks like real content."""
    if len(body) < floor:
        return f"body_too_small:{len(body)}<{floor}"
    title = _page_title(body)
    for marker in INTERSTITIAL_TITLES:
        if marker in title:
            return f"interstitial_title:{marker!r}"
    if len(body) < 8192 and REDIRECT_STUB_RE.search(body.decode("utf-8", "replace")):
        host = urllib.parse.urlsplit(target_url).hostname or ""
        if host and host.encode() in body:
            return "redirect_stub_to_origin"
    return None


def try_wayback(url: str, timeout: int) -> dict:
    snap_url, snap_ts, reason = None, None, ""
    status, raw, _, _ = _fetch("https://archive.org/wayback/available?url=" + urllib.parse.quote(url, safe=""), timeout)
    if status == 200:
        try:
            closest = json.loads(raw).get("archived_snapshots", {}).get("closest", {})
        except (ValueError, AttributeError):
            closest = {}
        if closest.get("available") and closest.get("url"):
            snap_url = closest["url"].replace("http://web.archive.org", "https://web.archive.org")
            snap_ts = closest.get("timestamp")
    if snap_url is None:
        # The discovery API is rate-limited harder than snapshot serving; /web/2/<url>
        # redirects to the newest snapshot when one exists.
        snap_url = "https://web.archive.org/web/2/" + url
    status, body, final_url, _ = _fetch(snap_url, timeout)
    if status != 200:
        reason = f"http_{status}"
    else:
        reason = validate(body, url) or ""
    if reason:
        return {"recovered": False, "route": "wayback", "reason": reason}
    if snap_ts is None:
        m = re.search(r"/web/(\d{14})", final_url)
        snap_ts = m.group(1) if m else None
    archived = f"{snap_ts[0:4]}-{snap_ts[4:6]}-{snap_ts[6:8]}" if snap_ts and len(snap_ts) >= 8 else None
    return {
        "recovered": True,
        "route": "wayback",
        "provenance": "snapshot",
        "snapshot_timestamp": snap_ts,
        "archived_date": archived,
        "source_url": final_url,
        "body": body,
    }


def pivot(url: str, timeout: int) -> list[dict]:
    parts = urllib.parse.urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    candidates = [base + p for p in PIVOT_PATHS]
    status, body, _, _ = _fetch(base + "/robots.txt", timeout)
    if status == 200:
        for line in body.decode("utf-8", "replace").splitlines():
            if line.lower().startswith("sitemap:"):
                sm = line.split(":", 1)[1].strip()
                if sm.startswith(("http://", "https://")) and sm not in candidates:
                    candidates.append(sm)
    if parts.path and parts.path not in ("", "/") and not parts.path.endswith(".json"):
        candidates.append(urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/") + ".json", parts.query, "")))
    out = []
    for cand in candidates:
        st, cbody, final, ctype = _fetch(cand, timeout)
        usable = st == 200 and len(cbody) > 200 and validate(cbody, url, floor=200) is None
        out.append({"url": cand, "final_url": final, "status": st, "content_type": ctype, "bytes": len(cbody), "usable": usable})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--json", action="store_true", help="print metadata as JSON")
    ap.add_argument("--out", help="write the recovered body to this file")
    ap.add_argument("--timeout", type=int, default=25)
    ap.add_argument("--pivot", action="store_true", help="list same-host alternatives instead of using the archive")
    args = ap.parse_args()

    if not args.url.startswith(("http://", "https://")):
        print("error: URL must start with http:// or https://", file=sys.stderr)
        return 2

    if args.pivot:
        found = pivot(args.url, args.timeout)
        usable = [c for c in found if c["usable"]]
        if args.json:
            print(json.dumps({"url": args.url, "candidates": found}, indent=2))
        else:
            for c in found:
                flag = "OK " if c["usable"] else "-- "
                print(f"{flag}{c['status']:>3}  {c['content_type'][:40]:<40}  {c['url']}")
        return 0 if usable else 1

    result = try_wayback(args.url, args.timeout)
    if not result["recovered"]:
        msg = {"recovered": False, "url": args.url, "reason": result.get("reason"),
               "hint": "No usable archive copy. Try --pivot, then a browser tool for public pages, else mark the source unreadable."}
        print(json.dumps(msg, indent=2) if args.json else msg["hint"] + f" ({msg['reason']})", file=sys.stderr)
        return 1

    body = result.pop("body")
    result.update({"url": args.url, "body_bytes": len(body)})
    if args.out:
        with open(args.out, "wb") as fh:
            fh.write(body)
        result["saved_to"] = args.out
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for k, v in result.items():
            print(f"{k}: {v}")
        if not args.out:
            print("\n--- body (first 2000 chars) ---")
            print(body[:2000].decode("utf-8", "replace"))
    print(f"\nNOTE: archived snapshot ({result.get('archived_date') or 'date unknown'}), not the live page. "
          "Cite it as archived on that date.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
