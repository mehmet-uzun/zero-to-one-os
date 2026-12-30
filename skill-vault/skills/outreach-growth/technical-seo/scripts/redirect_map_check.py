#!/usr/bin/env python3
"""
Redirect map check for a site move or URL restructure (read-only).

Reads an old -> new URL map (CSV with comma, semicolon or tab, or a Markdown table), requests every old URL,
follows redirects hop by hop and compares the full final URL (scheme, host, path,
query) with the map. Leave the new URL empty for a page dropped on purpose.
Levels: block, warn, and not_measured (403, 429, 5xx, failed request), which is
never counted as clean. Title and markup changes belong to drift_compare.py,
sitemap entries to sitemap_check.py, language links to hreflang_check.py.

Usage:
    python3 redirect_map_check.py map.csv --clicks search-console-pages.csv --json
    python3 redirect_map_check.py map.md --base-old https://old.example --base-new https://new.example

Exit code: 0 pass (warnings allowed), 1 blocked or incomplete, 2 bad input.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import time
from collections import Counter
from urllib.parse import parse_qsl, urldefrag, urljoin, urlparse

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
from bs4 import BeautifulSoup  # noqa: E402
from parse_html import parse_html  # noqa: E402
from robots_rules import _norm_path  # noqa: E402
from seo_http import fetch, origin_of  # noqa: E402

MAX_HOPS = 10  # Google follows up to 10 hops
OLD_NAMES = {"old", "old url", "old_url", "from", "source"}
NEW_NAMES = {"new", "new url", "new_url", "to", "target", "destination"}


def norm(url: str) -> str:
    """Comparable form: no fragment, lowercase scheme and host, no default port, '/' for an empty path, one percent-encoding."""
    p = urlparse(urldefrag(url.strip())[0])
    host = re.sub({"http": r":80$", "https": r":443$"}.get(p.scheme, r"$^"), "", p.netloc.lower())
    path, params, query = (_norm_path(x, literal=False) for x in (p.path or "/", p.params, p.query))
    return p._replace(netloc=host, path=path, params=params, query=query).geturl()


def delimiter(text: str) -> str:
    """Comma, semicolon (Excel in Turkish or German locales) or tab: the one in front of the second URL column, then the most frequent."""
    return max(",;\t", key=lambda d: (len(re.findall(re.escape(d) + r'\s*"?(?:https?://|/)', text)), text.count(d)))


def parse_map(text: str, base_old: str = "", base_new: str = "") -> list:
    lines = [ln.strip() for ln in text.lstrip("\ufeff").splitlines() if ln.strip()]
    table = [ln for ln in lines if ln.startswith("|") and not re.fullmatch(r"[|:\s-]+", ln)]
    rows = [ln[1:].removesuffix("|").split("|") for ln in table] or list(
        csv.reader(io.StringIO("\n".join(lines)), delimiter=delimiter("\n".join(lines))))
    rows = [[c.strip(" `") for c in r] for r in rows]
    old_i, new_i = 0, 1
    head = [c.lower() for c in rows[0]] if rows else []
    if OLD_NAMES & set(head):
        old_i = next(i for i, c in enumerate(head) if c in OLD_NAMES)
        new_i = next((i for i, c in enumerate(head) if c in NEW_NAMES), old_i + 1)
        rows = rows[1:]
    cells = [[r[i] if i < len(r) else "" for i in (old_i, new_i)] for r in rows]
    return [(urljoin(base_old, old), urljoin(base_new, new) if new else "") for old, new in cells if old]


def read_clicks(path: str) -> dict:
    """URL and clicks: the first two columns of a Search Console page export."""
    out, skipped = {}, 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        text = f.read()
    for n, r in enumerate(csv.reader(io.StringIO(text), delimiter=delimiter(text))):
        try:
            out[norm(r[0])] = float(re.sub(r"[.,\s](?=\d{3}(?!\d))", "", r[1]))  # 1,234 and 1.234 are thousands
        except (IndexError, ValueError):
            skipped += bool(n and r)  # the first row is the header
    if skipped:
        print(f"{path}: {skipped} row(s) without a readable URL and click count skipped", file=sys.stderr)
    return out


def blocks_index(html: str, header: str) -> bool:
    """noindex or none for Googlebot: robots and googlebot meta tags, X-Robots-Tag without rules named for another bot."""
    rules = [m.get("content") or "" for m in BeautifulSoup(html, "html.parser").find_all("meta")
             if (m.get("name") or "").strip().lower() in ("robots", "googlebot")]
    bot = "*"
    for part in header.lower().split(","):  # a bot name covers the values after it, up to the next bot name
        m = re.match(r"\s*(?!unavailable_after|max-)([a-z0-9_*-]+)\s*:(.*)", part)
        bot, part = (m.group(1), m.group(2)) if m else (bot, part)
        if bot in ("*", "googlebot"):
            rules.append(part)
    return any(v.strip() in ("noindex", "none") for r in rules for v in r.lower().split(","))


def resolve(base: str, target: str) -> str | None:
    """Absolute comparable URL, or None when the target is malformed."""
    try:
        target = target.encode("latin-1").decode("utf-8")  # raw UTF-8 header bytes arrive read as Latin-1
    except UnicodeError:
        pass
    try:
        return norm(urljoin(base, target))
    except ValueError:
        return None


def probe(url: str, public_only: bool, cache: dict, delay: float) -> dict:
    if url not in cache:
        time.sleep(delay)
        r = fetch(url, public_only=public_only, follow=False)
        res = {"status": r["status"], "error": r["error"], "next": None, "noindex": False, "canonical": None}
        location = r["headers"].get("location")
        if location and r["status"] in (301, 302, 303, 307, 308):
            res["next"] = resolve(url, location)
            res["bad_location"] = None if res["next"] else location
        elif r["status"] == 200:
            p = parse_html(r["text"], url)
            res["noindex"] = blocks_index(r["text"], r["headers"].get("x-robots-tag") or "")
            res["canonical"] = resolve(url, p["canonical"]) if p.get("canonical") else None
        cache[url] = res
    return cache[url]


def is_home(url: str) -> bool:
    return urlparse(url).path == "/" and not urlparse(url).query


def compare(final: str, new: str, old: str) -> tuple:
    """(level, code, detail) for a final URL that is not the mapped one."""
    a, b = urlparse(final), urlparse(new)
    if a[:3] == b[:3] and set(parse_qsl(b.query)) - set(parse_qsl(a.query)):
        return "block", "dropped_query", f"query of {new} is lost, landed on {final}"
    if is_home(final) and not is_home(old):
        return "block", "sent_to_home", f"expected {new}, landed on the home page"
    if a._replace(path=a.path.rstrip("/")) == b._replace(path=b.path.rstrip("/")):
        return "warn", "slash_mismatch", f"map says {new}, server ends on {final}"
    return "block", "wrong_target", f"expected {new}, landed on {final}"


def check_row(old: str, new: str, olds: set, get) -> dict:
    row = {"old": old, "expected": new, "final": old, "status": None, "hops": 0, "issues": []}

    def add(level, code, detail):
        row["issues"].append({"level": level, "code": code, "detail": detail})
        return row

    seen, codes, r = [old], [], get(old)
    while r["next"]:
        codes.append(r["status"])
        row.update(final=r["next"], status=r["status"], hops=len(codes))
        if r["next"] in seen or len(codes) > MAX_HOPS:
            return add("block", "loop", f"loops at {r['next']}" if r["next"] in seen else f"over {MAX_HOPS} hops")
        seen.append(r["next"])
        r = get(r["next"])
    final, status = seen[-1], r["status"]
    row["status"] = status
    if r.get("bad_location"):
        return add("block", "bad_location", f"{final} redirects to a malformed URL: {r['bad_location']}")
    if status is None or status in (403, 429) or (status >= 500 and not codes):
        return add("not_measured", "not_measured", f"{final}: {r['error'] or status}")
    if status == 200 and not codes and old != new:
        return add("block", "old_url_still_200", "the old URL still returns 200")
    if not new:
        return add("warn", "dropped_url_redirects", f"marked as dropped, redirects to {final}") if codes else row
    if not codes and old != new:
        return add("block", "missing_redirect", f"the old URL returns {status} without a redirect")
    if status != 200:
        return add("block", "target_not_200", f"{final} returns {status}")
    if {302, 303, 307} & set(codes):
        add("warn", "temporary_redirect", f"statuses {codes}: use 301 or 308 for a permanent move")
    if len(codes) > 1:
        add("warn", "chain", f"{len(codes)} hops: point the old URL at the final URL")
    if final != new:
        add(*compare(final, new, old))
    elif is_home(new) and not is_home(old):
        add("warn", "mapped_to_home", "deep page mapped to the home page: use the closest page, or 410")
    if r["noindex"]:
        add("block", "target_noindex", f"{final} is noindex")
    if r["canonical"] in olds:
        add("block", "canonical_to_old_url", f"{final} canonicalises to the old URL {r['canonical']}")
    elif r["canonical"] not in (None, final) and get(r["canonical"])["next"]:
        add("warn", "canonical_redirects", f"{final} canonicalises to {r['canonical']}, which redirects")
    return row


def check_map(pairs: list, *, clicks=None, max_rows: int = 500, home_limit: int = 3, delay: float = 0.3) -> dict:
    clicks, cache, targets = clicks or {}, {}, {}
    pairs = list(dict.fromkeys((norm(o), norm(n) if n else "") for o, n in pairs))
    pairs.sort(key=lambda p: -clicks.get(p[0], 0))  # busiest URLs first, so they survive --max-rows
    for old, new in pairs:
        targets.setdefault(old, []).append(new or "(dropped)")
    olds = {o for o, n in pairs if o != n}
    named = {origin_of(u) for p in pairs for u in p if u}  # hosts the operator wrote down; others must be public
    rows = []
    for old, new in pairs[:max_rows]:
        row = check_row(old, new, olds, lambda u: probe(u, origin_of(u) not in named, cache, delay))
        row["clicks"] = clicks.get(old)
        if len(targets[old]) > 1:
            row["issues"].append({"level": "block", "code": "conflicting_rows", "detail": " and ".join(targets[old])})
        rows.append(row)
    home = len({r["old"] for r in rows if r["hops"] and is_home(r["final"]) and not is_home(r["old"])})
    levels = {i["level"] for r in rows for i in r["issues"]}
    skipped = max(0, len(pairs) - max_rows)
    verdict = ("blocked" if "block" in levels or home >= home_limit else
               "incomplete" if "not_measured" in levels or skipped else
               "pass with warnings" if levels else "pass")
    return {"verdict": verdict, "rows_checked": len(rows), "rows_not_checked": skipped,
            "ok": sum(not r["issues"] for r in rows), "mass_home_redirect": home if home >= home_limit else 0,
            "counts": dict(Counter(i["code"] for r in rows for i in r["issues"])),
            "rows": [r for r in rows if r["issues"]]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Old to new URL redirect map check")
    ap.add_argument("map", help="CSV or Markdown table with old and new URL columns")
    ap.add_argument("--base-old", default="", help="origin for relative old paths")
    ap.add_argument("--base-new", default="", help="origin for relative new paths")
    ap.add_argument("--clicks", help="Search Console page export (CSV); busiest URLs first")
    ap.add_argument("--max-rows", type=int, default=500)
    ap.add_argument("--home-limit", type=int, default=3, help="deep URLs ending on the home page that block the map")
    ap.add_argument("--delay", type=float, default=0.3)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        with open(a.map, encoding="utf-8") as f:
            pairs = parse_map(f.read(), a.base_old, a.base_new)
        clicks = read_clicks(a.clicks) if a.clicks else {}
        bad = [u for p in pairs for u in p if u and urlparse(u).scheme not in ("http", "https")]
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if bad or not pairs:
        print("Error: " + (f"not an absolute http(s) URL: {bad[0]}" if bad else "no rows in the map"), file=sys.stderr)
        return 2
    rep = check_map(pairs, clicks=clicks, max_rows=a.max_rows, home_limit=a.home_limit, delay=a.delay)
    if a.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"{rep['verdict']}: {rep['rows_checked']} rows checked, {rep['ok']} clean, "
              f"{rep['rows_not_checked']} not checked, {rep['mass_home_redirect']} in a mass home redirect")
        for r in rep["rows"]:
            for i in r["issues"]:
                print(f"  [{i['level']}] {i['code']} {r['old']}: {i['detail']}")
    return 1 if rep["verdict"] in ("blocked", "incomplete") else 0


if __name__ == "__main__":
    raise SystemExit(main())
