#!/usr/bin/env python3
"""Rolling-origin backtest with naive baselines, WMAPE, bias and Forecast Value Added.

Standard library only. Input CSV columns: sku, period, qty (period must sort
correctly as text, for example 2025-03). Optional second CSV with an existing
forecast process: sku, period, forecast[, created_at] where created_at is an
ISO date; rows created on or after the start of their target period are
flagged as hindsight leakage and excluded.

Models always scored: naive (last period), seasonal_naive (same period one
season ago, only when the history holds at least two full seasons), ma3
(mean of the last 3 periods). With --forecasts the supplied process is scored
as "process" using the same actuals.

Usage:
  python3 forecast_backtest.py demand.csv --origins 6 --season 12 --raw-out backtest_rows.csv
  python3 forecast_backtest.py demand.csv --forecasts process.csv --json

Method: for each of the last N periods of every SKU, forecast one step ahead
from data strictly before that period (expanding window). WMAPE = sum|e| /
sum(actual); bias = sum(e) / sum(actual) with e = forecast - actual; FVA =
WMAPE(naive) - WMAPE(model). MAPE is reported only as a footnote together with
the number of zero-actual rows it had to drop. The script finishes by
recomputing WMAPE for every model from the raw backtest rows it wrote
(independent code path) and fails if the two disagree.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict


def read_csv(path, required):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if rows:
        missing = [c for c in required if c not in rows[0]]
        if missing:
            raise SystemExit(f"error: {path} lacks columns {missing}")
    return rows


def classify(series, cv_cut=0.5, cv_hi=1.0, zero_cut=0.25):
    """Smooth / erratic / intermittent / lumpy from CV and zero-period share."""
    mean = statistics.fmean(series)
    cv = (statistics.pstdev(series) / mean) if mean > 0 else float("inf")
    zeros = sum(1 for v in series if v == 0) / len(series)
    if zeros > zero_cut:
        return ("intermittent" if cv < cv_hi else "lumpy"), mean, cv, zeros
    return ("smooth" if cv < cv_cut else "erratic"), mean, cv, zeros


def make_forecasts(history, season):
    out = {"naive": history[-1], "ma3": statistics.fmean(history[-3:])}
    if season and len(history) >= 2 * season:
        out["seasonal_naive"] = history[-season]
    return out


def backtest(series_by_sku, origins, season, min_history):
    rows = []
    for sku, series in series_by_sku.items():
        periods = [p for p, _ in series]
        values = [q for _, q in series]
        for i in range(max(min_history, len(values) - origins), len(values)):
            for model, fc in make_forecasts(values[:i], season).items():
                rows.append({"sku": sku, "period": periods[i], "model": model,
                             "actual": values[i], "forecast": fc})
    return rows


def process_rows(forecast_rows, actual):
    rows, leaked = [], 0
    for r in forecast_rows:
        key = (r["sku"], r["period"])
        if key not in actual:
            continue
        created = (r.get("created_at") or "").strip()
        if created and created[: len(r["period"])] >= r["period"]:
            leaked += 1
            continue
        rows.append({"sku": r["sku"], "period": r["period"], "model": "process",
                     "actual": actual[key], "forecast": float(r["forecast"])})
    return rows, leaked


def score(rows):
    total = sum(r["actual"] for r in rows)
    if not rows or total <= 0:
        return {"rows": len(rows), "wmape": None, "bias": None, "mape": None, "mape_dropped": 0}
    abs_err = sum(abs(r["forecast"] - r["actual"]) for r in rows)
    err = sum(r["forecast"] - r["actual"] for r in rows)
    pos = [r for r in rows if r["actual"] > 0]
    mape = (statistics.fmean(abs(r["forecast"] - r["actual"]) / r["actual"] for r in pos)
            if pos else None)
    return {"rows": len(rows), "wmape": abs_err / total, "bias": err / total,
            "mape": mape, "mape_dropped": len(rows) - len(pos)}


def fmt(x):
    return "n/a" if x is None else f"{x:.1%}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("demand", help="CSV: sku,period,qty")
    ap.add_argument("--forecasts", help="CSV of an existing process: sku,period,forecast[,created_at]")
    ap.add_argument("--origins", type=int, default=6, help="last N periods per SKU to backtest (default 6)")
    ap.add_argument("--season", type=int, default=12, help="season length in periods, 0 disables (default 12)")
    ap.add_argument("--min-history", type=int, default=12, help="minimum periods before the first origin")
    ap.add_argument("--raw-out", help="write raw backtest rows to this CSV")
    ap.add_argument("--json", action="store_true", help="print machine-readable summary")
    args = ap.parse_args()

    demand = read_csv(args.demand, ["sku", "period", "qty"])
    by_sku = defaultdict(list)
    for r in demand:
        by_sku[r["sku"]].append((r["period"], float(r["qty"])))
    short, series_by_sku = [], {}
    for sku, series in by_sku.items():
        series.sort()
        if len(series) < args.min_history + 1:
            short.append(sku)
        else:
            series_by_sku[sku] = series
    if not series_by_sku:
        raise SystemExit("error: no SKU has enough history for a backtest")
    if any(len(s) - args.min_history < args.origins for s in series_by_sku.values()):
        print(f"note: some SKUs have fewer than {args.origins} origins available", file=sys.stderr)

    rows = backtest(series_by_sku, args.origins, args.season, args.min_history)
    leaked = 0
    if args.forecasts:
        actual = {(s, p): q for s, ser in series_by_sku.items() for p, q in ser}
        fc_rows = read_csv(args.forecasts, ["sku", "period", "forecast"])
        extra, leaked = process_rows(fc_rows, actual)
        rows += extra

    cls = {sku: classify([q for _, q in ser]) for sku, ser in series_by_sku.items()}
    for r in rows:
        r["segment"] = cls[r["sku"]][0]

    models = sorted({r["model"] for r in rows})
    overall = {m: score([r for r in rows if r["model"] == m]) for m in models}
    segments = sorted({r["segment"] for r in rows})
    seg_rows = {s: [r for r in rows if r["segment"] == s] for s in segments}
    by_seg = {s: {m: score([r for r in rows if r["model"] == m and r["segment"] == s])
                  for m in models} for s in segments}

    def fva(subset, m):
        """WMAPE(naive) - WMAPE(m) on exactly the (sku, period) rows model m covers."""
        keys = {(r["sku"], r["period"]) for r in subset if r["model"] == m}
        base = score([r for r in subset if r["model"] == "naive" and (r["sku"], r["period"]) in keys])
        mine = score([r for r in subset if r["model"] == m])
        if base["wmape"] is None or mine["wmape"] is None:
            return None
        return base["wmape"] - mine["wmape"]

    if args.raw_out:
        with open(args.raw_out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["sku", "period", "segment", "model", "actual", "forecast"])
            w.writeheader()
            w.writerows({k: r[k] for k in w.fieldnames} for r in rows)
        with open(args.raw_out, newline="", encoding="utf-8") as fh:  # independent recompute
            raw = list(csv.DictReader(fh))
        for m in models:
            sel = [r for r in raw if r["model"] == m]
            a = sum(abs(float(r["forecast"]) - float(r["actual"])) for r in sel)
            t = sum(float(r["actual"]) for r in sel)
            if overall[m]["wmape"] is not None and abs(a / t - overall[m]["wmape"]) > 1e-9:
                raise SystemExit(f"validation failed: WMAPE mismatch for {m}")

    result = {"skus": len(series_by_sku), "skipped_short_history": short,
              "hindsight_rows_excluded": leaked,
              "profile": {s: dict(zip(["segment", "mean", "cv", "zero_share"], v)) for s, v in cls.items()},
              "overall": {m: dict(overall[m], fva=fva(rows, m)) for m in models},
              "by_segment": {s: {m: dict(by_seg[s][m], fva=fva(seg_rows[s], m)) for m in models}
                             for s in segments},
              "validated_from_raw_rows": bool(args.raw_out)}
    if args.json:
        print(json.dumps(result, indent=2, default=str))
        return 0

    print(f"SKUs scored: {len(series_by_sku)}; skipped for short history: {len(short)}; "
          f"hindsight rows excluded: {leaked}")
    print("\nScoreboard (sorted by WMAPE); FVA = WMAPE(naive) - WMAPE(model) on the same rows, positive adds value")
    print(f"{'model':<16}{'rows':>6}{'WMAPE':>9}{'bias':>9}{'FVA':>9}   MAPE footnote")
    for m in sorted(models, key=lambda k: (overall[k]["wmape"] is None, overall[k]["wmape"] or 0)):
        o = overall[m]
        print(f"{m:<16}{o['rows']:>6}{fmt(o['wmape']):>9}{fmt(o['bias']):>9}{fmt(fva(rows, m)):>9}"
              f"   {fmt(o['mape'])} (dropped {o['mape_dropped']} zero-actual rows)")
    print("\nBy segment")
    for s in segments:
        n_sku = sum(1 for v in cls.values() if v[0] == s)
        print(f"  {s} ({n_sku} SKUs)")
        for m in models:
            t = by_seg[s][m]
            print(f"    {m:<16}WMAPE {fmt(t['wmape']):>7}  bias {fmt(t['bias']):>7}  FVA {fmt(fva(seg_rows[s], m)):>7}")
        worst = by_seg[s].get("naive", {}).get("wmape")
        if worst is not None and worst > 1.0:
            print("    note: naive WMAPE above 100 percent; this is an inventory-policy question, not a model question")
    if args.raw_out:
        print(f"\nraw rows written to {args.raw_out}; WMAPE recomputed from them for every model: OK")
    else:
        print("\nnote: pass --raw-out to write rows and recompute WMAPE from them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
