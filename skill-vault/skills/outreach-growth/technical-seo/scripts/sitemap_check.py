#!/usr/bin/env python3
"""
Sitemap audit: structure plus a reality cross-check of the URLs it lists.

1. Discovers sitemaps (robots.txt declarations and common paths) with
   sitemap_discovery, or takes --sitemap URL directly; follows indexes.
2. Structure: XML validity, 50,000 URL / 50 MB limits, host and protocol
   consistency, lastmod format and uniformity, priority/changefreq presence.
3. Reality check on a deterministic sample of listed URLs (redirects are NOT
   followed, so a 301 is seen as a 301): non-200, redirected, noindex (meta and
   X-Robots-Tag), canonical pointing elsewhere, blocked by robots.txt
   (asked as Googlebot; a URL closed only to this script is reported apart).
4. Missing-page candidates: same-site links on the start page that are absent
   from the sitemap (candidates only; indexability still has to be confirmed).

Usage:
    python3 sitemap_check.py https://example.com --sample 50 --json
    python3 sitemap_check.py https://example.com --sitemap https://example.com/sitemap_index.xml
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from urllib.parse import urldefrag, urlparse

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
from lxml import etree  # noqa: E402
from parse_html import parse_html  # noqa: E402
from seo_http import USER_AGENT, fetch, load_robots, origin_of  # noqa: E402
from sitemap_discovery import discover_sitemaps  # noqa: E402
from url_safety import validate_url  # noqa: E402

MAX_URLS = 50_000
MAX_BYTES = 50 * 1024 * 1024
W3C_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?)?)?$")
PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)


def parse_sitemap(url: str, depth: int, report: dict, urls: dict, seen: set) -> None:
    if url in seen or depth > 2:
        return
    seen.add(url)
    r = fetch(url, follow=True, max_bytes=MAX_BYTES, headers={"Accept": "application/xml,text/xml,*/*"})
    node = {"url": url, "status": r["status"], "kind": None, "url_count": 0, "issues": []}
    report["sitemaps"].append(node)
    if r["error"] or r["status"] != 200:
        node["issues"].append(f"fetch failed: {r['error'] or r['status']}")
        return
    if r["truncated"]:
        node["issues"].append("larger than 50 MB uncompressed: split it with a sitemap index")
        return
    body = r["text"].encode("utf-8")
    if b"<!DOCTYPE" in body.upper():
        node["issues"].append("DOCTYPE not allowed in sitemap XML; not parsed")
        return
    try:
        root = etree.fromstring(body, PARSER)
    except etree.XMLSyntaxError as exc:
        node["issues"].append(f"invalid XML: {exc}")
        return
    kind = etree.QName(root).localname
    node["kind"] = kind
    if kind == "sitemapindex":
        for loc in root.iter("{*}loc"):
            parse_sitemap((loc.text or "").strip(), depth + 1, report, urls, seen)
        return
    if kind != "urlset":
        node["issues"].append(f"unsupported root element {kind}")
        return
    lastmods, flags = [], {"priority": 0, "changefreq": 0}
    for u in root.findall("{*}url"):
        loc = u.find("{*}loc")
        if loc is None or not (loc.text or "").strip():
            continue
        href = loc.text.strip()
        lm = u.find("{*}lastmod")
        lm_text = (lm.text or "").strip() if lm is not None else None
        urls[href] = lm_text
        if lm_text is not None:
            lastmods.append(lm_text)
        for tag in flags:
            if u.find("{*}" + tag) is not None:
                flags[tag] += 1
    node["url_count"] = len(root.findall("{*}url"))
    if node["url_count"] > MAX_URLS:
        node["issues"].append(f"{node['url_count']} URLs exceeds the 50,000 limit: split with a sitemap index")
    bad = [x for x in lastmods if not W3C_DATE.match(x)]
    if bad:
        node["issues"].append(f"{len(bad)} lastmod value(s) are not W3C Datetime, e.g. {bad[0]!r}")
    if len(lastmods) > 20 and len(set(lastmods)) == 1:
        node["issues"].append("every lastmod is identical: likely a build date, not a content date")
    elif len(lastmods) > 20 and len(set(x[:10] for x in lastmods)) == 1:
        node["issues"].append("every lastmod falls on one day: check it is not set to 'today' on each build")
    if any(flags.values()):
        node["issues"].append(f"priority/changefreq present ({flags}); Google ignores them, do not spend effort here")
    hosts = {urlparse(h).netloc for h in urls}
    if len(hosts) > 1:
        node["issues"].append(f"URLs span several hosts: {sorted(hosts)[:4]}")
    if any(urlparse(h).scheme == "http" for h in list(urls)[:5000]):
        node["issues"].append("http:// URLs listed; list https canonical URLs only")


def sample(items: list, n: int) -> list:
    if len(items) <= n:
        return items
    step = len(items) / n
    return [items[int(i * step)] for i in range(n)]


def check_url(url: str, rp) -> dict:
    res = {"url": url, "issue": None, "detail": None}
    if rp is not None and not rp.can_fetch("Googlebot", url):
        res.update(issue="blocked_by_robots", detail="listed but disallowed for Googlebot in robots.txt")
        return res
    if rp is not None and not rp.can_fetch(USER_AGENT, url):
        res.update(issue="not_checked_audit_blocked", detail="open to Googlebot, closed to this audit script: not fetched")
        return res
    r = fetch(url, follow=False)
    if r["error"]:
        res.update(issue="fetch_error", detail=r["error"])
    elif r["status"] and 300 <= r["status"] < 400:
        res.update(issue="redirect", detail=f"{r['status']} -> {r['headers'].get('location')}")
    elif r["status"] != 200:
        res.update(issue="non_200", detail=str(r["status"]))
    else:
        xrt = r["headers"].get("x-robots-tag", "").lower()
        p = parse_html(r["text"], url)
        meta = (p.get("meta_robots") or "").lower()
        canon = (p.get("canonical") or "").strip()
        if "noindex" in xrt or "noindex" in meta:
            res.update(issue="noindex", detail=xrt or meta)
        elif canon and urldefrag(canon)[0].rstrip("/") != url.rstrip("/"):
            res.update(issue="canonical_elsewhere", detail=canon)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="Sitemap structure and reality check")
    ap.add_argument("url", help="site URL")
    ap.add_argument("--sitemap", help="audit this sitemap URL instead of discovering")
    ap.add_argument("--sample", type=int, default=50, help="URLs to fetch for the reality check")
    ap.add_argument("--delay", type=float, default=0.3)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not validate_url(a.url):
        print("Error: URL must be a public http(s) address", file=sys.stderr)
        return 2

    origin = origin_of(a.url)
    report = {"site": origin, "declared_in_robots": [], "sitemaps": [], "total_urls": 0,
              "reality_check": {"sampled": 0, "buckets": {}}, "missing_candidates": [], "notes": []}
    entry_points = [a.sitemap] if a.sitemap else []
    if not entry_points:
        d = discover_sitemaps(a.url)
        report["declared_in_robots"] = [x["url"] for x in d.get("declared", [])]
        entry_points = [x["url"] for x in d.get("found", [])]
        if not entry_points:
            report["notes"].append("no valid sitemap found after robots.txt declarations and common paths")
        if not report["declared_in_robots"] and entry_points:
            report["notes"].append("sitemap exists but is not declared in robots.txt")
    urls: dict = {}
    seen: set = set()
    for ep in entry_points:
        parse_sitemap(ep, 0, report, urls, seen)
    report["total_urls"] = len(urls)

    rp = load_robots(origin)
    if rp is None:
        report["notes"].append("robots.txt unreadable, 429 or 5xx: robots conflicts were not checked")
    picked = sample(sorted(urls), a.sample)
    buckets: dict = {}
    for u in picked:
        time.sleep(a.delay)
        res = check_url(u, rp)
        if res["issue"]:
            buckets.setdefault(res["issue"], []).append({"url": u, "detail": res["detail"]})
    report["reality_check"] = {
        "sampled": len(picked),
        "of_total": len(urls),
        "clean": len(picked) - sum(len(v) for v in buckets.values()),
        "buckets": buckets,
    }

    if urls:
        home = fetch(a.url, follow=True)
        if home["status"] == 200:
            p = parse_html(home["text"], home["final_url"])
            listed = {x.rstrip("/") for x in urls}
            for link in p["links"]["internal"][:200]:
                href = urldefrag(link["href"])[0]
                if href.rstrip("/") not in listed and not urlparse(href).query and href not in report["missing_candidates"]:
                    report["missing_candidates"].append(href)
            report["missing_candidates"] = report["missing_candidates"][:30]
            report["notes"].append("missing_candidates are start-page links absent from the sitemap; confirm each is indexable before adding")

    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"site: {origin}  sitemaps: {len(report['sitemaps'])}  URLs listed: {report['total_urls']}")
        for s in report["sitemaps"]:
            print(f"  {s['url']} [{s['kind']}] {s['url_count']} urls")
            for i in s["issues"]:
                print(f"     - {i}")
        rc = report["reality_check"]
        print(f"reality check: {rc['sampled']} sampled, {rc.get('clean', 0)} clean")
        for k, v in rc["buckets"].items():
            print(f"  {k}: {len(v)} (e.g. {v[0]['url']} {v[0]['detail']})")
        if report["missing_candidates"]:
            print(f"missing-page candidates ({len(report['missing_candidates'])}): " + ", ".join(report["missing_candidates"][:8]))
        for n in report["notes"]:
            print("note:", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
