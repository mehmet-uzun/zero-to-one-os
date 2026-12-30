#!/usr/bin/env python3
"""Safety stock with an empirical stress test (standard library only).

For each SKU: demand mean, sigma, CV, zero-period share, variability class,
formula safety stock and reorder point, then a replay of the real history that
reports the cycle service and fill rate the formula actually delivers, plus the
cost of nines (safety stock at 90/95/98/99 percent targets).

Input CSV columns: sku, period, qty. Optional: --lt (lead time in periods),
--lt-sd (lead time standard deviation in periods), --service (target).

Replay rule: every window of LT consecutive periods is one protection interval.
Cycle service is the share of windows whose demand is at most ROP; fill rate is
sum(min(window demand, ROP)) / sum(window demand). Windows overlap, so the
numbers describe the history, not independent trials.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from statistics import NormalDist, fmean, stdev

MIN_PERIODS = 12
NINES = (0.90, 0.95, 0.98, 0.99)


def read_demand(path: str) -> dict[str, list[tuple[str, float]]]:
    series: dict[str, list[tuple[str, float]]] = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = {"sku", "period", "qty"} - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"missing columns: {', '.join(sorted(missing))}")
        for row in reader:
            try:
                qty = float(row["qty"])
            except ValueError:
                raise SystemExit(f"non-numeric qty for sku {row['sku']!r}: {row['qty']!r}")
            if qty < 0:
                raise SystemExit(f"negative qty for sku {row['sku']!r} in {row['period']!r}")
            series[row["sku"]].append((row["period"], qty))
    return series


def classify(cv: float, zero_share: float) -> str:
    if zero_share > 0.25:
        return "Z (intermittent)"
    if cv >= 1.0:
        return "Z"
    if cv >= 0.5:
        return "Y"
    return "X"


def safety_stock(z: float, sigma: float, mu: float, lt: float, lt_sd: float) -> float:
    return z * math.sqrt(lt * sigma**2 + (mu**2) * lt_sd**2)


def replay(qty: list[float], lt: int, rop: float) -> tuple[float, float, int]:
    windows = [sum(qty[i : i + lt]) for i in range(len(qty) - lt + 1)]
    if not windows:
        return float("nan"), float("nan"), 0
    covered = sum(1 for w in windows if w <= rop)
    demanded = sum(windows)
    served = sum(min(w, rop) for w in windows)
    fill = served / demanded if demanded > 0 else float("nan")
    return covered / len(windows), fill, len(windows)


def analyse(path: str, lt: int, lt_sd: float, service: float) -> dict:
    nd = NormalDist()
    z_target = nd.inv_cdf(service)
    rows, skipped = [], []
    raw_total = 0.0
    for sku, points in sorted(read_demand(path).items()):
        qty = [q for _, q in points]
        raw_total += sum(qty)
        if len(qty) < MIN_PERIODS:
            skipped.append({"sku": sku, "periods": len(qty), "units": sum(qty), "reason": f"fewer than {MIN_PERIODS} periods"})
            continue
        mu, sigma = fmean(qty), stdev(qty)
        cv = sigma / mu if mu > 0 else float("inf")
        zero_share = sum(1 for q in qty if q == 0) / len(qty)
        ss = safety_stock(z_target, sigma, mu, lt, lt_sd)
        rop = mu * lt + ss
        cycle, fill, n_windows = replay(qty, lt, rop)
        rows.append(
            {
                "sku": sku,
                "periods": len(qty),
                "mu": mu,
                "sigma": sigma,
                "cv": cv,
                "zero_share": zero_share,
                "class": classify(cv, zero_share),
                "safety_stock": ss,
                "rop": rop,
                "windows": n_windows,
                "achieved_cycle_service": cycle,
                "achieved_fill_rate": fill,
                "formula_optimistic": bool(cycle < service - 0.02 or (fill == fill and fill < service - 0.02)),
                "cost_of_nines": {
                    f"{int(t * 100)}%": safety_stock(nd.inv_cdf(t), sigma, mu, lt, lt_sd) for t in NINES
                },
            }
        )
    return {
        "inputs": {"lt_periods": lt, "lt_sd_periods": lt_sd, "service_target": service, "z": z_target},
        "reconciliation": {"total_units_in_csv": raw_total, "total_units_in_analysed_skus": sum(r["mu"] * r["periods"] for r in rows), "total_units_in_skipped_skus": sum(x["units"] for x in skipped)},
        "skus": rows,
        "skipped": skipped,
        "notes": [
            "Formula assumes roughly normal demand; Z and intermittent SKUs are expected to fall short.",
            "Zero-demand windows pass cycle service for free; read fill rate on intermittent items.",
            "State whether the contract target is cycle service or fill rate before presenting.",
        ],
    }


def clean(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def fmt(value: float, digits: int = 1) -> str:
    return "n/a" if value != value or value in (float("inf"), float("-inf")) else f"{value:.{digits}f}"


def render_markdown(report: dict) -> str:
    inp = report["inputs"]
    out = [
        f"Lead time {inp['lt_periods']} periods (sd {inp['lt_sd_periods']}), target {inp['service_target']:.1%}, z = {inp['z']:.3f}",
        "",
        "| SKU | mu | sigma | CV | class | SS | ROP | cycle svc | fill rate | trust |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in report["skus"]:
        trust = "optimistic, use quantile sizing or a policy change" if r["formula_optimistic"] else "formula holds"
        out.append(
            f"| {r['sku']} | {fmt(r['mu'])} | {fmt(r['sigma'])} | {fmt(r['cv'], 2)} | {r['class']} | "
            f"{fmt(r['safety_stock'])} | {fmt(r['rop'])} | {fmt(r['achieved_cycle_service'] * 100)}% | "
            f"{fmt(r['achieved_fill_rate'] * 100)}% | {trust} |"
        )
    out += ["", "Cost of nines (safety stock units)", "", "| SKU | " + " | ".join(f"{int(t * 100)}%" for t in NINES) + " |", "|---|" + "---|" * len(NINES)]
    for r in report["skus"]:
        out.append(f"| {r['sku']} | " + " | ".join(fmt(r["cost_of_nines"][f"{int(t * 100)}%"]) for t in NINES) + " |")
    if report["skipped"]:
        out += ["", "Skipped: " + "; ".join(f"{s['sku']} ({s['reason']})" for s in report["skipped"])]
    rec = report["reconciliation"]
    out += ["", f"Reconciliation: raw CSV units {fmt(rec['total_units_in_csv'], 0)} = analysed {fmt(rec['total_units_in_analysed_skus'], 0)} + skipped {fmt(rec['total_units_in_skipped_skus'], 0)}"]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", help="demand history CSV with columns sku, period, qty (periods in time order)")
    parser.add_argument("--lt", type=int, default=1, help="lead time in demand periods (default 1)")
    parser.add_argument("--lt-sd", type=float, default=0.0, help="lead time standard deviation in periods (default 0)")
    parser.add_argument("--service", type=float, default=0.95, help="cycle service target, 0.5 to 0.9999 (default 0.95)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of markdown tables")
    args = parser.parse_args(argv)
    if args.lt < 1 or args.lt_sd < 0 or not 0.5 <= args.service < 0.9999:
        parser.error("--lt must be >= 1, --lt-sd >= 0 and --service within [0.5, 0.9999)")
    report = analyse(args.csv, args.lt, args.lt_sd, args.service)
    if args.json:
        print(json.dumps(clean(report), indent=2, allow_nan=False))
    else:
        sys.stdout.write(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
