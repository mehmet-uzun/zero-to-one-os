#!/usr/bin/env python3
"""Decision-grade Pareto table (standard library only).

Input CSV columns: category, impact (count, minutes or cost per row or already summed) and
optionally group (line, shift, period) and exposure (machine-hours, orders, units; one value
per row, summed per group). Optional --merge file with lines "synonym=canonical" merges
near-duplicate categories before counting.

Prints the ranked table (category, impact, share, cumulative), the "Other" share against the
15 percent rule, the merges applied and, with --group, the ranking per group and the rank
change between the two latest groups (stability check). With exposure, impact is divided by
exposure per group so lines or shifts compare fairly.

Usage:
  python3 pareto.py downtime.csv
  python3 pareto.py downtime.csv --group period --merge merges.txt --top 8
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict


def rank(totals):
    tot = sum(totals.values()) or 1.0
    cum, out = 0.0, []
    for i, (c, v) in enumerate(sorted(totals.items(), key=lambda kv: -kv[1]), start=1):
        cum += v
        out.append((i, c, v, v / tot, cum / tot))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--group", help="column to compare rankings across (e.g. period)")
    ap.add_argument("--merge", help="file of synonym=canonical lines")
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args()
    merges = {}
    if a.merge:
        for line in open(a.merge, encoding="utf-8"):
            if "=" in line:
                k, v = line.strip().split("=", 1)
                merges[k.strip().lower()] = v.strip()
    with open(a.csv, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or not {"category", "impact"} <= set(rows[0]):
        raise SystemExit("error: need columns category, impact")
    applied, totals, groups = set(), defaultdict(float), defaultdict(lambda: defaultdict(float))
    exposure = defaultdict(float)
    for r in rows:
        c = r["category"].strip()
        canon = merges.get(c.lower(), c)
        if canon != c:
            applied.add(f"{c} -> {canon}")
        g = r.get(a.group) if a.group else "all"
        groups[g][canon] += float(r["impact"])
        exposure[g] += float(r.get("exposure") or 0)
    use_exp = all(exposure[g] > 0 for g in groups) and any(exposure.values())
    for g in groups:
        for c in groups[g]:
            v = groups[g][c] / exposure[g] if use_exp else groups[g][c]
            groups[g][c] = v
            totals[c] += v
    print(f"unit: {'impact per exposure unit' if use_exp else 'impact as given'}; groups: {len(groups)}")
    print(f"{'#':>2} {'category':<28}{'impact':>12}{'share':>8}{'cum':>8}")
    table = rank(totals)
    for i, c, v, s, cu in table[: a.top]:
        print(f"{i:>2} {c:<28}{v:>12.4g}{s:>8.1%}{cu:>8.1%}")
    other = sum(s for _, c, _, s, _ in table if c.lower() in {"other", "others", "misc", "miscellaneous"})
    if other > 0.15:
        print(f"WARNING: Other is {other:.0%} (> 15%); the categorization failed, split it first")
    if table and table[0][1].lower() in {"other", "others", "misc", "miscellaneous"}:
        print("WARNING: Other is the tallest bar")
    if applied:
        print("merges applied:", "; ".join(sorted(applied)))
    if a.group and len(groups) >= 2:
        keys = sorted(groups)[-2:]
        r1 = {c: i for i, c, *_ in rank(groups[keys[0]])}
        r2 = {c: i for i, c, *_ in rank(groups[keys[1]])}
        print(f"\nrank stability {keys[0]} -> {keys[1]} (top categories of the latest group)")
        for c, i in sorted(r2.items(), key=lambda kv: kv[1])[:5]:
            print(f"  {c:<28}{r1.get(c, '-')} -> {i}")
        print("only categories that stay on top across comparable periods deserve investment")
    return 0


if __name__ == "__main__":
    sys.exit(main())
