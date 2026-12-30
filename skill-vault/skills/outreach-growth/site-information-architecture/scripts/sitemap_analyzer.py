#!/usr/bin/env python3
"""sitemap_analyzer.py: structure analysis of an XML sitemap (input for a restructure).

Reports URL depth distribution, top directories, URL patterns, dynamic (query string) URLs,
deep pages, same-slug siblings in different folders, URL hygiene (uppercase, underscores,
mixed trailing slash) and orphan candidates (pages whose parent section is not in the sitemap).
With --links (CSV of "from,to" internal link edges from a crawler export) it also computes
real inbound link counts, orphans and click depth from the homepage.

Usage
  python3 sitemap_analyzer.py sitemap.xml
  python3 sitemap_analyzer.py https://example.com/sitemap.xml      (http and https only)
  cat sitemap.xml | python3 sitemap_analyzer.py -
  python3 sitemap_analyzer.py sitemap.xml --links links.csv --json
  python3 sitemap_analyzer.py --demo

A sitemap index lists its child sitemaps and exits; run the tool on each child.
Stdlib only. Exit 0 when parsed, 1 on input error.
"""
import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from urllib.parse import urlparse

DEMO = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://example.com/</loc></url>
<url><loc>https://example.com/pricing</loc></url>
<url><loc>https://example.com/features</loc></url>
<url><loc>https://example.com/features/analytics</loc></url>
<url><loc>https://example.com/blog</loc></url>
<url><loc>https://example.com/blog/email-tips</loc></url>
<url><loc>https://example.com/resources/email-tips</loc></url>
<url><loc>https://example.com/resources/guides/email/cold-outreach/advanced/templates</loc></url>
<url><loc>https://example.com/Search?q=cold+email&amp;sort=recent</loc></url>
<url><loc>https://example.com/old_page/</loc></url>
</urlset>
"""

DEEP = 4


def local(tag):
    return tag.rsplit("}", 1)[-1]


def fetch(source):
    if source == "-":
        return sys.stdin.read()
    if re.match(r"^https?://", source, re.I):
        req = urllib.request.Request(source, headers={"User-Agent": "sitemap-analyzer/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read(20 * 1024 * 1024).decode("utf-8", errors="replace")
    if re.match(r"^[a-z][a-z0-9+.-]*://", source, re.I):
        raise ValueError("only http and https URLs are supported")
    with open(source, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def parse(content):
    """Returns (kind, entries). kind is 'urlset' or 'index'; entries are dicts with url and lastmod."""
    if re.search(r"<!DOCTYPE|<!ENTITY", content, re.I):
        raise ValueError("DOCTYPE or ENTITY declarations are not accepted in a sitemap")
    root = ET.fromstring(content)
    kind = "index" if local(root.tag) == "sitemapindex" else "urlset"
    entries = []
    for node in root:
        loc = lastmod = None
        for child in node:
            name = local(child.tag)
            if name == "loc" and child.text:
                loc = child.text.strip()
            elif name == "lastmod" and child.text:
                lastmod = child.text.strip()
        if loc:
            entries.append({"url": loc, "lastmod": lastmod})
    return kind, entries


def path_of(url):
    return urlparse(url).path or "/"


def depth(path):
    return len([p for p in path.strip("/").split("/") if p])


def pattern(path):
    parts = [p for p in path.strip("/").split("/") if p]
    out = [p if re.match(r"^[a-z][a-z-]{0,28}$", p) else "{slug}" for p in parts]
    return "/" + "/".join(out)


def norm(path):
    return "/" + path.strip("/").lower() if path.strip("/") else "/"


def analyze(entries):
    urls = [e["url"] for e in entries]
    paths = [path_of(u) for u in urls]
    depths = Counter(depth(p) for p in paths)
    top_dirs = Counter(p.strip("/").split("/")[0] for p in paths if p.strip("/"))
    patterns = Counter(pattern(p) for p in paths)
    dynamic = [u for u in urls if urlparse(u).query]
    deep = [(u, depth(path_of(u))) for u in urls if depth(path_of(u)) >= DEEP]

    by_slug = defaultdict(list)
    for u in urls:
        segs = [s for s in path_of(u).strip("/").split("/") if s]
        if segs:
            by_slug[segs[-1].lower()].append(u)
    dup = []
    for slug, group in by_slug.items():
        parents = {"/".join(path_of(u).strip("/").split("/")[:-1]) for u in group}
        if len(group) > 1 and len(parents) > 1:
            dup.append({"slug": slug, "urls": group})

    hygiene = {
        "uppercase": [u for u in urls if path_of(u) != path_of(u).lower()],
        "underscore": [u for u in urls if "_" in path_of(u)],
        "trailing_slash": [u for u in urls if path_of(u) != "/" and path_of(u).endswith("/")],
        "no_trailing_slash": [u for u in urls if path_of(u) != "/" and not path_of(u).endswith("/")],
    }
    mixed_slash = bool(hygiene["trailing_slash"]) and bool(hygiene["no_trailing_slash"])

    known = {norm(p) for p in paths}
    orphan_candidates = []
    for u, p in zip(urls, paths):
        parent = norm("/".join(p.strip("/").split("/")[:-1]))
        if depth(p) >= 2 and parent not in known:
            orphan_candidates.append(u)

    return {
        "total_urls": len(urls),
        "depth_distribution": dict(sorted(depths.items())),
        "deep_share_pct": round(100 * sum(v for k, v in depths.items() if k >= DEEP) / max(len(urls), 1), 1),
        "top_directories": dict(top_dirs.most_common(15)),
        "top_patterns": [{"pattern": p, "count": c} for p, c in patterns.most_common(10)],
        "dynamic_urls": dynamic,
        "deep_pages": deep,
        "same_slug_different_folder": dup,
        "hygiene": {k: len(v) for k, v in hygiene.items()},
        "mixed_trailing_slash": mixed_slash,
        "orphan_candidates_no_parent_in_sitemap": orphan_candidates,
    }


def link_graph(urls, links_path):
    """Inbound counts, orphans and click depth from the homepage using a from,to CSV."""
    edges = defaultdict(set)
    with open(links_path, newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            if len(row) >= 2 and row[0].lower() not in ("from", "source"):
                edges[norm(path_of(row[0]))].add(norm(path_of(row[1])))
    inbound = Counter()
    for src, targets in edges.items():
        for t in targets:
            if t != src:
                inbound[t] += 1
    sitemap_paths = {norm(path_of(u)): u for u in urls}
    home = "/"
    dist = {home: 0}
    queue = deque([home])
    while queue:
        cur = queue.popleft()
        for nxt in edges.get(cur, ()):
            if nxt not in dist:
                dist[nxt] = dist[cur] + 1
                queue.append(nxt)
    orphans = [u for p, u in sitemap_paths.items() if p != home and inbound[p] == 0]
    unreachable = [u for p, u in sitemap_paths.items() if p not in dist]
    too_deep = [(u, dist[p]) for p, u in sitemap_paths.items() if dist.get(p, 0) > 3]
    return {
        "edges": sum(len(v) for v in edges.values()),
        "orphans_in_sitemap": orphans,
        "unreachable_from_home": unreachable,
        "deeper_than_3_clicks": too_deep,
        "least_linked": [{"url": sitemap_paths[p], "inbound": inbound[p]}
                         for p in sorted(sitemap_paths, key=lambda x: inbound[x])[:10] if p != home],
        "most_linked": [{"path": p, "inbound": c} for p, c in inbound.most_common(10)],
    }


def show(res, graph):
    n = res["total_urls"]
    print(f"URLs: {n}\n\nDepth distribution")
    for d, c in res["depth_distribution"].items():
        print(f"  depth {d}: {c:5d}  ({100*c/max(n,1):.1f}%)")
    print(f"  share at depth {DEEP}+: {res['deep_share_pct']}%  "
          f"({'ok' if res['deep_share_pct'] < 5 else 'acceptable' if res['deep_share_pct'] < 15 else 'too deep'})")
    print("\nTop directories")
    for d, c in res["top_directories"].items():
        print(f"  /{d:<28s} {c:5d}")
    print("\nURL patterns")
    for p in res["top_patterns"]:
        print(f"  {p['pattern']:<44s} {p['count']:5d}")
    print("\nHygiene", res["hygiene"], "| mixed trailing slash:", res["mixed_trailing_slash"])
    for key, label in (("dynamic_urls", "Dynamic URLs (keep out of the sitemap, canonicalize)"),
                       ("orphan_candidates_no_parent_in_sitemap", "Orphan candidates (parent section not listed)")):
        items = res[key]
        if items:
            print(f"\n{label}: {len(items)}")
            for u in items[:5]:
                print("  ", u)
    if res["deep_pages"]:
        print(f"\nDeep pages: {len(res['deep_pages'])} (add shortcut links or flatten)")
        for u, d in res["deep_pages"][:5]:
            print(f"   depth {d}: {u}")
    if res["same_slug_different_folder"]:
        print(f"\nSame slug in different folders: {len(res['same_slug_different_folder'])} (merge or canonicalize)")
        for item in res["same_slug_different_folder"][:5]:
            print("  ", item["slug"], "->", ", ".join(item["urls"]))
    if graph:
        print(f"\nLink graph ({graph['edges']} edges)")
        print("  orphans in sitemap:", len(graph["orphans_in_sitemap"]))
        print("  unreachable from home:", len(graph["unreachable_from_home"]))
        print("  deeper than 3 clicks:", len(graph["deeper_than_3_clicks"]))
        for u in graph["orphans_in_sitemap"][:10]:
            print("   orphan:", u)


def main():
    ap = argparse.ArgumentParser(description="Analyze sitemap structure.")
    ap.add_argument("source", nargs="?", help="file path, http(s) URL, or - for stdin")
    ap.add_argument("--links", help="CSV of internal link edges: from,to")
    ap.add_argument("--json", action="store_true", help="print JSON only")
    ap.add_argument("--demo", action="store_true", help="run on a built-in sample")
    a = ap.parse_args()
    if not a.source and not a.demo:
        ap.print_help()
        return 1
    try:
        content = DEMO if a.demo else fetch(a.source)
        kind, entries = parse(content)
    except (OSError, ValueError, ET.ParseError, urllib.error.URLError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if kind == "index":
        print("Sitemap index. Child sitemaps (run the tool on each):")
        for e in entries:
            print("  ", e["url"])
        return 0
    if not entries:
        print("error: no URLs found", file=sys.stderr)
        return 1
    res = analyze(entries)
    graph = None
    if a.links:
        try:
            graph = link_graph([e["url"] for e in entries], a.links)
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
    if a.json:
        print(json.dumps({"analysis": res, "link_graph": graph}, indent=2))
    else:
        show(res, graph)
    return 0


if __name__ == "__main__":
    sys.exit(main())
