#!/usr/bin/env python3
"""
Broken link finder: bounded breadth-first crawl of one site.

- Crawls same-host HTML pages starting at the given URL (default 50 pages). When that URL
  redirects to another host (example.com to www.example.com), the final host is crawled.
- Honours robots.txt for the crawl itself; a 429 or 5xx robots.txt stops the crawl
  (Google stops crawling on it) and is reported.
- Checks every link found with HEAD, falling back to GET on 403/405/501.
- Maps each broken target to every page that links to it.
- --edges-out writes the same-host link graph as a from,to CSV (final URLs after
  redirects) for sitemap_analyzer.py --links. When "crawl_complete" is false, a
  page without inbound links is only an orphan candidate.
- Sequential, with a polite delay. All requests go through url_safety.

Usage:
    python3 broken_links.py https://example.com --max-pages 50 --max-links 400 --delay 0.5 --json
    python3 broken_links.py https://example.com --edges-out links.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections import deque
from urllib.parse import urldefrag, urljoin, urlparse

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
from bs4 import BeautifulSoup  # noqa: E402
from seo_http import USER_AGENT, fetch, load_robots, origin_of  # noqa: E402
from url_safety import validate_url  # noqa: E402

SKIP_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "sms:", "#")


def extract_links(html: str, base: str) -> list:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.lower().startswith(SKIP_SCHEMES):
            continue
        url = urldefrag(urljoin(base, href))[0]
        if urlparse(url).scheme in ("http", "https"):
            out.append(url)
    return out


def check_link(url: str, cache: dict, delay: float) -> dict:
    if url in cache:
        return cache[url]
    if not validate_url(url):
        res = {"status": None, "error": "blocked by url_safety (non-public address)"}
    else:
        time.sleep(delay)
        r = fetch(url, method="HEAD", follow=True, timeout=15)
        if r["status"] in (403, 405, 501) or (r["error"] and r["status"] is None):
            r = fetch(url, method="GET", follow=True, timeout=15, max_bytes=1024)
        res = {"status": r["status"], "error": r["error"], "final_url": r["final_url"],
               "hops": len(r["redirect_chain"])}
    cache[url] = res
    return res


def crawl(start: str, max_pages: int, max_links: int, delay: float) -> dict:
    origin = origin_of(start)
    host = urlparse(start).netloc
    rp = load_robots(origin)
    limited = "unreadable, 429 or 5xx (crawl limited to the start URL)"
    report = {"start_url": start, "robots": "ok" if rp else limited,
              "pages_crawled": 0, "links_checked": 0, "broken": [], "warnings": [], "page_errors": [],
              "crawl_complete": True, "incomplete_reasons": [], "edges": []}
    incomplete = set() if rp else {"robots.txt unreadable"}
    finals: dict = {}  # crawled page -> URL after redirects
    queue, seen = deque([start]), {start}
    cache: dict = {}
    sources: dict = {}  # target -> list of source pages
    while queue and report["pages_crawled"] < max_pages:
        page = queue.popleft()
        if rp is not None and not rp.can_fetch(USER_AGENT, page):
            report["warnings"].append(f"skipped (robots.txt): {page}")
            incomplete.add("pages skipped by robots.txt")
            continue
        if rp is None and page != start:
            continue
        time.sleep(delay)
        r = fetch(page, follow=True)
        report["pages_crawled"] += 1
        if r["error"] or (r["status"] or 0) >= 400:
            report["page_errors"].append({"url": page, "status": r["status"], "error": r["error"]})
            if r["status"] not in (404, 410):  # a missing page has no links to lose
                incomplete.add("pages that could not be read")
            continue
        finals[page] = urldefrag(r["final_url"])[0]
        if page == start and urlparse(finals[page]).netloc != host:
            host = urlparse(finals[page]).netloc
            seen.add(finals[page])
            rp = load_robots(origin_of(finals[page]))
            if rp is None:
                report["robots"] = limited
                incomplete.add("robots.txt unreadable")
        if r["truncated"]:
            incomplete.add("pages cut at the HTML size cap")
        if "html" not in r["headers"].get("content-type", "html"):
            continue
        for link in extract_links(r["text"], r["final_url"]):
            sources.setdefault(link, [])
            if page not in sources[link]:
                sources[link].append(page)
            if urlparse(link).netloc == host and link not in seen:
                seen.add(link)
                queue.append(link)
    if queue:
        incomplete.add("stopped at --max-pages")
    for target, srcs in sources.items():
        if report["links_checked"] >= max_links:
            report["warnings"].append(f"stopped at --max-links {max_links}; {len(sources) - max_links} links unchecked")
            incomplete.add("stopped at --max-links")
            break
        res = check_link(target, cache, delay)
        report["links_checked"] += 1
        status = res.get("status")
        if status is None or status >= 400:
            report["broken"].append({
                "target": target, "status": status, "error": res.get("error"),
                "internal": urlparse(target).netloc == host, "found_on": srcs[:10],
                "found_on_count": len(srcs),
            })
        elif res.get("hops", 0) > 1:
            report["warnings"].append(f"redirect chain of {res['hops']} hops: {target} -> {res.get('final_url')}")
    edges = set()
    for target, srcs in sources.items():
        dst = finals.get(target) or urldefrag(cache.get(target, {}).get("final_url") or target)[0]
        edges.update((finals[s], dst) for s in srcs if finals[s] != dst)
    report["edges"] = sorted(e for e in edges if urlparse(e[0]).netloc == host == urlparse(e[1]).netloc)
    report["incomplete_reasons"] = sorted(incomplete)
    report["crawl_complete"] = not incomplete
    report["broken"].sort(key=lambda b: (not b["internal"], -(b["status"] or 0)))
    return report


def write_edges(path: str, edges: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("from", "to"), *edges])


def main() -> int:
    ap = argparse.ArgumentParser(description="Bounded broken link finder")
    ap.add_argument("url")
    ap.add_argument("--max-pages", type=int, default=50)
    ap.add_argument("--max-links", type=int, default=400)
    ap.add_argument("--delay", type=float, default=0.5)
    ap.add_argument("--edges-out", metavar="CSV", help="write same-host link edges as from,to")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not validate_url(a.url):
        print("Error: URL must be a public http(s) address", file=sys.stderr)
        return 2
    rep = crawl(a.url, a.max_pages, a.max_links, a.delay)
    edges = rep.pop("edges")
    rep["edge_count"] = len(edges)
    if a.edges_out:
        try:
            write_edges(a.edges_out, edges)
        except OSError as exc:
            print(f"Error: cannot write {a.edges_out}: {exc}", file=sys.stderr)
            return 2
        if not rep["crawl_complete"]:
            print(f"incomplete crawl ({'; '.join(rep['incomplete_reasons'])}): pages without inbound links "
                  "are orphan candidates, not orphans", file=sys.stderr)
    if a.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"pages crawled: {rep['pages_crawled']}, links checked: {rep['links_checked']}, "
              f"broken: {len(rep['broken'])}")
        for b in rep["broken"]:
            kind = "internal" if b["internal"] else "external"
            print(f"  [{b['status'] or b['error']}] {kind} {b['target']} (on {b['found_on_count']} page(s), e.g. {b['found_on'][0]})")
        for w in rep["warnings"]:
            print("  note:", w)
    return 1 if rep["broken"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
