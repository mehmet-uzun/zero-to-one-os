#!/usr/bin/env python3
"""url_pattern_generator.py: plan the URL space of a template page set before building it.

Input JSON
{
  "template": "{tool}-vs-{competitor}",
  "variables": {"tool": ["Slack", "Teams"], "competitor": ["Zoom", "Webex"]},
  "base_url": "https://example.com/compare",
  "symmetric": true            optional: treat "a-vs-b" and "b-vs-a" as one page (default true)
}

Usage
  python3 url_pattern_generator.py config.json [--unique-rows N] [--json]
  python3 url_pattern_generator.py --demo

--unique-rows N is the number of rows of genuinely unique data you hold. When the page count
exceeds it, the report says to cut variables (pages should not outnumber defensible rows).

Checks: page count against the 100 / 500 gates, URL length, slug hygiene, duplicate slugs,
symmetric duplicates, self-pairs, different values with one slug (C, C++), values with no Latin letters. Stdlib only. Exit 0 always except input error (1).
"""
import argparse
import json
import re
import sys
import unicodedata
from itertools import product

WARN_PAGES = 100
STOP_PAGES = 500
MAX_URL = 100
# Letters NFKD does not decompose; without this the ascii step deletes them silently.
LETTERS = str.maketrans({"ı": "i", "ß": "ss", "ø": "o", "ł": "l", "æ": "ae",
                         "đ": "d", "œ": "oe", "þ": "th", "ð": "d", "ħ": "h", "ŧ": "t", "ŋ": "n"})


def slugify(value):
    text = unicodedata.normalize("NFKD", str(value).lower().translate(LETTERS)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def generate(cfg):
    names = list(cfg["variables"])
    base = cfg.get("base_url", "https://example.com").rstrip("/")
    symmetric = cfg.get("symmetric", True)
    seen_sets, seen_urls, rows, dup_slugs, skipped_self, skipped_sym = set(), set(), [], [], 0, 0
    # Checked before the self-pair test: two empty slugs are equal and would be dropped as a self-pair.
    empty = list(dict.fromkeys(str(v) for n in names for v in cfg["variables"][n] if not slugify(v)))
    by_slug = {}
    for v in dict.fromkeys(str(v) for n in names for v in cfg["variables"][n]):
        by_slug.setdefault(slugify(v), {}).setdefault(v.casefold(), v)
    collisions = [list(vals.values()) for s, vals in by_slug.items() if s and len(vals) > 1]
    for combo in product(*(cfg["variables"][n] for n in names)):
        slugs = [slugify(v) for v in combo]
        if not all(slugs):
            continue
        if len(set(slugs)) != len(slugs):
            skipped_self += 1
            continue
        key = frozenset(slugs)
        if symmetric and len(names) > 1 and key in seen_sets:
            skipped_sym += 1
            continue
        seen_sets.add(key)
        slug = cfg["template"]
        for n, s in zip(names, slugs):
            slug = slug.replace("{" + n + "}", s)
        url = f"{base}/{slug}"
        if url in seen_urls:
            dup_slugs.append(url)
            continue
        seen_urls.add(url)
        rows.append({"url": url, "variables": dict(zip(names, combo))})
    return rows, {"self_pairs_skipped": skipped_self, "symmetric_duplicates_skipped": skipped_sym,
                  "duplicate_urls": dup_slugs, "empty_slugs": empty, "slug_collisions": collisions}


def assess(rows, extra, unique_rows):
    n = len(rows)
    issues, warnings = [], []
    if n >= STOP_PAGES:
        issues.append(f"{n} pages: stop. 500+ pages need explicit approval, a content audit and a staged rollout.")
    elif n >= WARN_PAGES:
        warnings.append(f"{n} pages: 100+ pages need a content review before publishing; roll out in batches of 50-100.")
    if unique_rows is not None and n > unique_rows:
        issues.append(f"{n} pages but only {unique_rows} rows of unique data: cut variables until pages <= unique rows.")
    long_urls = [r["url"] for r in rows if len(r["url"]) > MAX_URL]
    if long_urls:
        warnings.append(f"{len(long_urls)} URLs longer than {MAX_URL} characters.")
    if extra["duplicate_urls"]:
        issues.append(f"{len(extra['duplicate_urls'])} duplicate URLs after slugging.")
    if extra["symmetric_duplicates_skipped"]:
        warnings.append(f"{extra['symmetric_duplicates_skipped']} symmetric duplicates dropped (A-vs-B and B-vs-A are one page).")
    if extra["self_pairs_skipped"]:
        warnings.append(f"{extra['self_pairs_skipped']} self-pair combinations dropped.")
    if extra["slug_collisions"]:
        issues.append(f"{len(extra['slug_collisions'])} slugs are shared by different values, so pages were merged or left out; "
                      f"give each value its own slug: {'; '.join(', '.join(c) for c in extra['slug_collisions'][:10])}")
    if extra["empty_slugs"]:
        issues.append(f"{len(extra['empty_slugs'])} values give an empty slug, their pages were left out; "
                      f"supply a Latin slug by hand: {', '.join(extra['empty_slugs'][:10])}")
    return {"pages": n, "avg_url_length": sum(len(r["url"]) for r in rows) // max(n, 1),
            "issues": issues, "warnings": warnings}


DEMO = {"template": "{tool}-vs-{competitor}",
        "variables": {"tool": ["Slack", "Teams", "Discord"], "competitor": ["Slack", "Teams", "Zoom"]},
        "base_url": "https://example.com/compare"}


def main():
    ap = argparse.ArgumentParser(description="Plan a template page set URL space.")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--unique-rows", type=int)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    try:
        if a.demo:
            cfg = DEMO
        elif a.config:
            with open(a.config, encoding="utf-8") as f:
                cfg = json.load(f)
        else:
            ap.print_help()
            return 1
        if not isinstance(cfg.get("variables"), dict) or "template" not in cfg:
            raise ValueError("config needs 'template' and 'variables'")
        rows, extra = generate(cfg)
    except (OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    res = assess(rows, extra, a.unique_rows)
    if a.json:
        print(json.dumps({"config": cfg, "assessment": res, "urls": rows}, indent=2))
        return 0
    print(f"Template: {cfg['template']}\nPages: {res['pages']}  average URL length: {res['avg_url_length']}")
    for m in res["issues"]:
        print("ISSUE  ", m)
    for m in res["warnings"]:
        print("WARNING", m)
    print("Sample URLs")
    for r in rows[:10]:
        print("  ", r["url"])
    if len(rows) > 10:
        print(f"   ... and {len(rows) - 10} more")
    return 0


if __name__ == "__main__":
    sys.exit(main())
