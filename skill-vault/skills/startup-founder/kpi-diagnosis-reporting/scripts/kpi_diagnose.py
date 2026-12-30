#!/usr/bin/env python3
"""Findings for an additive KPI: what moved, versus which baseline, driven by which segment.

Standard library only. Input: long CSV with columns period, value and any number of
dimension columns (region, carrier, category, ...); an optional metric column holds several
KPIs in one file. Values must be additive (sums of volume, revenue, minutes, defects). For
ratios (service level, conversion) diagnose numerator and denominator separately, then
combine in the narrative.

For each metric: current period, previous period, mean of the previous N periods (baseline,
default 8). A finding is created only when the move versus baseline exceeds --threshold-pct.
Each finding is decomposed per dimension: segment contribution = (segment current - segment
baseline) / (total current - total baseline). At most --max-findings findings are kept, the
largest absolute moves first. A data-quality footer lists duplicates, missing and negative
values, and a recomputation check of the headline value from raw rows.

Usage:
  python3 kpi_diagnose.py kpi.csv --dims region,carrier --threshold-pct 5
  python3 kpi_diagnose.py kpi.csv --dims category --current 2025-W14 --baseline-n 8 --json
Periods must sort correctly as text (2025-W14, 2025-03).
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict


def load(path, dims):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    need = {"period", "value", *dims}
    if not rows or not need <= set(rows[0]):
        raise SystemExit(f"error: need columns {sorted(need)} and at least one row")
    return rows


def quality(rows, dims):
    issues, seen, clean = [], set(), []
    for i, r in enumerate(rows, start=2):
        key = (r.get("metric", ""), r["period"], *(r[d] for d in dims))
        if key in seen:
            issues.append(f"line {i}: duplicate key {key}")
            continue
        seen.add(key)
        try:
            v = float(r["value"])
        except (TypeError, ValueError):
            issues.append(f"line {i}: non-numeric value {r['value']!r}")
            continue
        if v < 0:
            issues.append(f"line {i}: negative value {v}")
        clean.append((r.get("metric") or "value", r["period"], tuple(r[d] for d in dims), v))
    return clean, issues


def fmt_pct(x):
    return "n/a" if x is None else f"{x:+.1%}"


def diagnose(clean, dims, current, baseline_n, thr):
    by_metric = defaultdict(list)
    for m, p, seg, v in clean:
        by_metric[m].append((p, seg, v))
    findings, headline = [], {}
    for m, recs in by_metric.items():
        periods = sorted({p for p, _, _ in recs})
        cur = current or periods[-1]
        if cur not in periods:
            continue
        prior = [p for p in periods if p < cur][-baseline_n:]
        if not prior:
            continue
        tot = defaultdict(float)
        for p, _, v in recs:
            tot[p] += v
        base = statistics.fmean(tot[p] for p in prior)
        prev = tot[prior[-1]]
        headline[m] = {"current": tot[cur], "previous": tot[prior[-1]], "baseline": base,
                       "baseline_periods": len(prior)}
        if base == 0:
            continue
        move = (tot[cur] - base) / base
        if abs(move) < thr:
            continue
        drivers = []
        for di, d in enumerate(dims):
            segs = defaultdict(lambda: defaultdict(float))
            for p, seg, v in recs:
                segs[seg[di]][p] += v
            delta = tot[cur] - base
            contrib = {s: (pp.get(cur, 0.0) - statistics.fmean(pp.get(p, 0.0) for p in prior)) / delta
                       for s, pp in segs.items()}
            top = max(contrib, key=lambda s: abs(contrib[s]))
            drivers.append({"dimension": d, "segment": top, "share_of_move": contrib[top]})
        main = max(drivers, key=lambda x: abs(x["share_of_move"])) if drivers else None
        findings.append({"metric": m, "period": cur, "move_vs_baseline": move,
                         "move_vs_previous": (tot[cur] - prev) / prev if prev else None,
                         "tag": "positive" if move > 0 else "negative", "main_driver": main,
                         "drivers": drivers})
    findings.sort(key=lambda f: abs(f["move_vs_baseline"]), reverse=True)
    return findings, headline


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--dims", default="", help="comma-separated dimension columns")
    ap.add_argument("--current", help="period to report (default: latest)")
    ap.add_argument("--baseline-n", type=int, default=8)
    ap.add_argument("--threshold-pct", type=float, default=5.0)
    ap.add_argument("--max-findings", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    dims = [d for d in a.dims.split(",") if d]
    rows = load(a.csv, dims)
    clean, issues = quality(rows, dims)
    findings, headline = diagnose(clean, dims, a.current, a.baseline_n, a.threshold_pct / 100)
    kept = findings[: a.max_findings]
    for m, h in headline.items():  # recompute headline from raw rows, independent path
        cur = a.current or max(r["period"] for r in rows if (r.get("metric") or "value") == m)
        raw = sum(float(r["value"]) for r in rows if (r.get("metric") or "value") == m
                  and r["period"] == cur and r["value"] not in ("", None))
        dup_free = abs(raw - h["current"]) < 1e-9
        if not dup_free:
            issues.append(f"{m}: headline {h['current']:.6g} differs from raw sum {raw:.6g} (duplicates dropped?)")
    out = {"headline": headline, "findings": kept, "suppressed_findings": len(findings) - len(kept),
           "data_quality": issues}
    if a.json:
        print(json.dumps(out, indent=2, default=str))
        return 0
    for m, h in headline.items():
        print(f"{m}: current {h['current']:.6g}, previous {h['previous']:.6g}, "
              f"baseline({h['baseline_periods']}p) {h['baseline']:.6g}")
    print(f"\nFindings (threshold {a.threshold_pct}% vs baseline, max {a.max_findings}):")
    if not kept:
        print("  none beyond threshold")
    for f in kept:
        d = f["main_driver"]
        drv = f"{d['dimension']}={d['segment']} (~{d['share_of_move']:.0%} of the move)" if d else "no dimension given"
        print(f"  [{f['tag']}] {f['metric']} moved {fmt_pct(f['move_vs_baseline'])} vs baseline "
              f"({fmt_pct(f['move_vs_previous'])} vs previous) - main contributor {drv} - next step: drill into it")
    if out["suppressed_findings"]:
        print(f"  ({out['suppressed_findings']} smaller findings suppressed)")
    print("\nData quality:", "; ".join(issues) if issues else "no issues found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
