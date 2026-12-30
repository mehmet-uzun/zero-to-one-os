#!/usr/bin/env python3
"""batch_uniqueness.py: measure near-duplicate pages in a generated batch before publishing it.

Input: a JSONL file, one page per line, or a folder of rendered .html files.
  {"url": "/ankara", "title": "...", "h1": "...", "body": "plain text", "vars": ["Ankara"]}
"vars" is optional: the template values of that page. They are masked before comparing, so a page
where only the city name was swapped scores 0 percent unique (the swap test).

Usage
  python3 batch_uniqueness.py pages.jsonl [--location] [--max-pages N] [--json]
  python3 batch_uniqueness.py rendered-html/

Per page
  unique_pct    share of its 5-word sequences that its closest sibling does not have
  template_pct  share of its 5-word sequences found on more than half of the pages
Gates (library rules, not search engine rules): unique under 30 stop, under 40 warning; with
--location and 30+ pages under 60 stop; template over 60 warning. Pages with fewer than 5 words
cannot be measured and stop the batch. Duplicate titles and H1s are listed over all pages.

Batches above --max-pages are compared on an evenly spaced sample and the report says so.
No network, stdlib only. Exit 0 pass or warning, 1 stop, 2 input error.
"""
import argparse
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

N = 5
STOP_UNIQUE, WARN_UNIQUE, LOCATION_UNIQUE, WARN_TEMPLATE = 30, 40, 60, 60
LOCATION_PAGES = 30
HIDDEN = {"script", "style", "noscript", "template", "svg"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = {"title": [], "h1": [], "body": []}
        self.open, self.hidden = set(), 0

    def handle_starttag(self, tag, attrs):
        if tag in HIDDEN:
            self.hidden += 1
        elif tag in ("title", "h1"):
            self.open.add(tag)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in HIDDEN:
            self.hidden = max(0, self.hidden - 1)
        self.open.discard(tag)

    def handle_data(self, data):
        if self.hidden:
            return
        if "title" in self.open:
            self.parts["title"].append(data)
            return
        if "h1" in self.open:
            self.parts["h1"].append(data)
        self.parts["body"].append(data)


def load(path):
    p = Path(path)
    pages = []
    if p.is_dir():
        for f in sorted(p.rglob("*.html")):
            parser = Page()
            parser.feed(f.read_text(encoding="utf-8", errors="replace"))
            parser.close()
            page = {k: " ".join("".join(parser.parts[k]).split()) for k in ("title", "h1")}
            pages.append(dict(page, url=f.relative_to(p).as_posix(), body=" ".join(parser.parts["body"])))
    else:
        with open(p, encoding="utf-8-sig") as fh:
            for i, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                row = json.loads(line)
                if not isinstance(row, dict) or not isinstance(row.get("body"), str) \
                        or not isinstance(row.get("vars", []), list):
                    raise ValueError(f"line {i}: needs an object with a text 'body' (and 'vars' as a list)")
                pages.append(dict(row, url=str(row.get("url") or f"line {i}")))
    if len(pages) < 2:
        raise ValueError("needs at least two pages to compare")
    return pages


def fold(text):
    return str(text or "").replace("İ", "i").lower()


def shingles(page):
    text = fold(page["body"])
    for v in sorted((fold(v).strip() for v in page.get("vars", [])), key=len, reverse=True):
        if v:
            text = re.sub(r"(?<!\w)" + re.escape(v) + r"(?!\w)", " _var_ ", text)
    words = re.findall(r"\w+", text)
    return {" ".join(words[i:i + N]) for i in range(len(words) - N + 1)}


def duplicates(pages, field):
    seen = {}
    for p in pages:
        value = " ".join(fold(p.get(field)).split())
        if value:
            seen.setdefault(value, []).append(p["url"])
    return [{"value": v, "urls": u} for v, u in seen.items() if len(u) > 1]


def analyse(pages, location=False, max_pages=500):
    total = len(pages)
    chosen = pages if total <= max_pages else [pages[i * total // max_pages] for i in range(max_pages)]
    sets = [(p["url"], shingles(p)) for p in chosen]
    unmeasured = [u for u, s in sets if not s]
    sets = [(u, s) for u, s in sets if s]
    counts = Counter(g for _, s in sets for g in s)
    template = {g for g, c in counts.items() if len(sets) > 1 and c * 2 > len(sets)}
    best = [(0, None)] * len(sets)
    for i, (url, s) in enumerate(sets):
        for j in range(i):
            shared = len(s & sets[j][1])
            if shared > best[i][0]:
                best[i] = (shared, sets[j][0])
            if shared > best[j][0]:
                best[j] = (shared, url)
    rows = [{"url": u, "unique_pct": round(100 * (1 - b[0] / len(s)), 1), "closest": b[1],
             "template_pct": round(100 * len(s & template) / len(s), 1)} for (u, s), b in zip(sets, best)]
    rows.sort(key=lambda r: r["unique_pct"])

    floor = LOCATION_UNIQUE if location and total >= LOCATION_PAGES else STOP_UNIQUE
    issues, warnings = [], []
    low = sum(r["unique_pct"] < floor for r in rows)
    if low:
        issues.append(f"{low} pages under {floor} percent unique against their closest sibling.")
    if unmeasured:
        issues.append(f"{len(unmeasured)} pages have fewer than {N} words of body text and were not measured.")
    near = sum(floor <= r["unique_pct"] < WARN_UNIQUE for r in rows)
    if near:
        warnings.append(f"{near} pages under {WARN_UNIQUE} percent unique.")
    heavy = sum(r["template_pct"] > WARN_TEMPLATE for r in rows)
    if heavy:
        warnings.append(f"{heavy} pages are more than {WARN_TEMPLATE} percent shared template text.")
    titles, h1s = duplicates(pages, "title"), duplicates(pages, "h1")
    for name, dup in (("titles", titles), ("H1s", h1s)):
        if dup:
            warnings.append(f"{len(dup)} {name} are used on more than one page.")
    if len(chosen) < total:
        warnings.append(f"Only a sample of {len(chosen)} of {total} pages was compared; "
                        "the closest sibling may be outside it, so real uniqueness can be lower.")
    return {"verdict": "stop" if issues else "warning" if warnings else "pass", "pages_total": total,
            "pages_compared": len(chosen), "issues": issues, "warnings": warnings, "unmeasured": unmeasured,
            "duplicate_titles": titles, "duplicate_h1": h1s, "pages": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Near-duplicate check for a generated page batch.")
    ap.add_argument("source", help="JSONL file or folder of .html files")
    ap.add_argument("--location", action="store_true", help="location set: 60 percent gate from 30 pages up")
    ap.add_argument("--max-pages", type=int, default=500)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.max_pages < 2:
            raise ValueError("--max-pages must be at least 2")
        res = analyse(load(a.source), a.location, a.max_pages)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Verdict: {res['verdict']}  pages: {res['pages_total']}  compared: {res['pages_compared']}")
        for m in res["issues"]:
            print("ISSUE  ", m)
        for m in res["warnings"]:
            print("WARNING", m)
        print("Least unique pages (unique, template, page, closest sibling)")
        for r in res["pages"][:10]:
            print(f"   {r['unique_pct']:5.1f}%  {r['template_pct']:5.1f}%  {r['url']}  ~  {r['closest'] or '-'}")
    return 1 if res["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
