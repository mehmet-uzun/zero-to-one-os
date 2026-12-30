#!/usr/bin/env python3
"""Verify that known backlinks still exist (stdlib only, read-only GET/HEAD).

Usage:
  python3 verify_backlinks.py --target https://example.com/ --links links.json [--head-only] [--json]
  printf 'https://blog.example.org/post\n' | python3 verify_backlinks.py --target https://example.com/ --links -

--links: JSON list of {"source_url": "..."} (or of plain URL strings), or a text file with one URL per line.

Statuses (never claim more than was observed):
  verified         target link found in the page HTML (anchor, rel flags recorded)
  link_removed     page fetched, server-rendered, link absent
  unverifiable_js  link absent but the page looks JS-rendered or is a social platform: cannot conclude
  lost             HTTP 404/410
  moved            source redirected to another host and the link was not found there
  blocked          401/403/429: the site refused the check; cannot conclude
  exists           --head-only: the page responds 200 (no link check)
  error            network or safety error (reason in "error")
Section 6 of the skill: only report "link removed" for link_removed.
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
from html.parser import HTMLParser

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from safe_fetch import fetch  # noqa: E402

DELAY = 1.0
_last = {}
SOCIAL = ("instagram.com", "facebook.com", "twitter.com", "x.com", "tiktok.com", "linkedin.com", "pinterest.com", "youtube.com", "reddit.com")
JS_MARKERS = ('<div id="root"', '<div id="app"', '<div id="__next"', "__NEXT_DATA__", "__nuxt", "ng-app=", "ng-version=", "data-reactroot")


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self._cur, self.text_len, self._skip = [], None, 0, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag == "a" and a.get("href"):
            self._cur = {"href": a["href"], "rel": (a.get("rel") or "").lower().split(), "text": ""}
            self.links.append(self._cur)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if tag == "a":
            self._cur = None

    def handle_data(self, data):
        if self._skip:
            return
        self.text_len += len(data.strip())
        if self._cur is not None:
            self._cur["text"] += data


def norm(url):
    p = urllib.parse.urlparse(url.lower())
    host = p.netloc[4:] if p.netloc.startswith("www.") else p.netloc
    return host, (p.path.rstrip("/") or "/")


def polite(host):
    wait = DELAY - (time.time() - _last.get(host, 0))
    if wait > 0 and host in _last:
        time.sleep(wait)
    _last[host] = time.time()


def verify_one(source, target, head_only=False, timeout=20, allow_private=False):
    r = {"source_url": source, "target_url": target, "status": "error", "http_status": None, "match_type": None,
         "anchor_text": None, "rel": [], "redirect_url": None, "error": None}
    polite(urllib.parse.urlparse(source).netloc)
    res = fetch(source, "HEAD" if head_only else "GET", timeout, allow_private)
    if head_only and res["status"] in (403, 405, 501):
        res = fetch(source, "GET", timeout, allow_private)
        head_only = False
    r["http_status"] = res["status"]
    if res["final_url"] != source:
        r["redirect_url"] = res["final_url"]
    if res["error"]:
        r["error"] = res["error"]
        return r
    st = res["status"]
    if st in (404, 410):
        r["status"] = "lost"
        return r
    if st in (401, 403, 429):
        r["status"] = "blocked"
        r["error"] = "site refused the request; link state unknown"
        return r
    if st is None or st >= 400:
        r["error"] = "http %s" % st
        return r
    if head_only:
        r["status"] = "exists"
        return r
    html = res["text"]
    parser = _Links()
    try:
        parser.feed(html)
    except Exception as e:
        r["error"] = "parse: %s" % e
        return r
    thost, tpath = norm(target)
    base = res["final_url"]
    for link in parser.links:
        href = urllib.parse.urljoin(base, link["href"].strip())
        if not href.lower().startswith(("http://", "https://")):
            continue
        h, p = norm(href)
        if (h, p) == (thost, tpath):
            kind = "exact_url"
        elif h == thost:
            kind = "domain"
        elif h.endswith("." + thost):
            kind = "subdomain"
        else:
            continue
        r.update(status="verified", match_type=kind, anchor_text=re.sub(r"\s+", " ", link["text"]).strip()[:200],
                 rel=[x for x in link["rel"] if x in ("nofollow", "sponsored", "ugc")] or ["follow"])
        return r
    src_host = norm(base)[0]
    js_shell = any(m.lower() in html.lower() for m in JS_MARKERS) or (len(html) > 5000 and parser.text_len < 200)
    if js_shell or any(src_host == s or src_host.endswith("." + s) for s in SOCIAL):
        r["status"] = "unverifiable_js"
        r["error"] = "page looks JS-rendered or is a social platform; absence of the link is not proven"
    elif r["redirect_url"] and norm(r["redirect_url"])[0] != norm(source)[0]:
        r["status"] = "moved"
    else:
        r["status"] = "link_removed"
    return r


def load_links(path):
    raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    try:
        data = json.loads(raw)
        if not isinstance(data, list):
            data = [data]
    except json.JSONDecodeError:
        data = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.startswith("#")]
    return [d if isinstance(d, str) else d.get("source_url", "") for d in data]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True)
    ap.add_argument("--links", required=True)
    ap.add_argument("--head-only", action="store_true")
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--allow-private", action="store_true", help="testing only: disable the SSRF guard")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    results = [verify_one(s, a.target, a.head_only, a.timeout, a.allow_private) for s in load_links(a.links) if s]
    summary = {}
    for r in results:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    out = {"target_url": a.target, "summary": dict(total=len(results), **summary), "results": results}
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print("Target: %s  checked: %d  %s" % (a.target, len(results), summary))
        for r in results:
            print("  [%-15s] %s %s" % (r["status"], r["source_url"], ("rel=" + ",".join(r["rel"])) if r["rel"] else ""))


if __name__ == "__main__":
    main()
