#!/usr/bin/env python3
"""Dependency-free sample size and duration calculator for two-arm comparisons.

Use when numpy, scipy and statsmodels are not installed. Covers a two-proportion
z-test and a two-sample comparison of means (normal approximation), prints a
power/MDE trade-off table and a run-length estimate. For anything beyond these
two tests (ANOVA, regression, clusters, mixed models) use power.py or
simulate_power.py.

Usage:
  python3 sample_size_fallback.py --test proportion --baseline 0.05 --mde 0.20 \
      --alpha 0.05 --power 0.80 --daily-traffic 4000 --table
  python3 sample_size_fallback.py --test mean --baseline-mean 42.3 --baseline-std 18.1 \
      --mde 0.10 --format json

--mde is a RELATIVE change (0.20 = +20 percent of the baseline).
Duration = n per variant / (daily traffic / variants). Lock the stopping rule
(fixed n or a sequential plan) before launch; do not stop at the first p < 0.05.
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def normal_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2))


def normal_ppf(p: float) -> float:
    """Inverse normal CDF by bisection."""
    if not 0 < p < 1:
        raise ValueError(f"probability must be in (0, 1), got {p}")
    lo, hi = -10.0, 10.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if normal_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def n_proportion(baseline: float, mde: float, alpha: float, power: float) -> int:
    """n per variant: (z_a/2 + z_b)^2 * (p1(1-p1) + p2(1-p2)) / (p1 - p2)^2."""
    p1, p2 = baseline, baseline * (1 + mde)
    if not (0 < p1 < 1) or not (0 < p2 < 1):
        raise ValueError(f"rates must be in (0, 1): baseline={p1}, treatment={p2:.4f}")
    za, zb = normal_ppf(1 - alpha / 2), normal_ppf(power)
    return math.ceil((za + zb) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)


def n_mean(mean: float, std: float, mde: float, alpha: float, power: float) -> int:
    """n per variant: 2 * sd^2 * (z_a/2 + z_b)^2 / delta^2, delta = mde * mean."""
    delta = abs(mde * mean)
    if delta == 0:
        raise ValueError("mde * baseline mean is 0; cannot size for a zero effect")
    za, zb = normal_ppf(1 - alpha / 2), normal_ppf(power)
    return math.ceil(2 * std ** 2 * (za + zb) ** 2 / delta ** 2)


def duration_days(n_per_variant: int, daily_traffic: int, variants: int) -> int:
    return math.ceil(n_per_variant / (daily_traffic / variants))


def compute(args) -> int:
    if args.test == "proportion":
        if args.baseline is None:
            raise ValueError("--baseline is required for --test proportion")
        return n_proportion(args.baseline, args.mde, args.alpha, args.power)
    if args.baseline_mean is None or args.baseline_std is None:
        raise ValueError("--baseline-mean and --baseline-std are required for --test mean")
    return n_mean(args.baseline_mean, args.baseline_std, args.mde, args.alpha, args.power)


def table(args) -> None:
    powers = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
    mdes = [args.mde * f for f in (0.5, 0.75, 1.0, 1.5, 2.0)]
    print(f"n per variant (alpha={args.alpha}); rows = relative MDE, columns = power")
    print("  MDE     | " + " | ".join(f"{p:>9.0%}" for p in powers))
    for m in mdes:
        cells = []
        for p in powers:
            try:
                if args.test == "proportion":
                    n = n_proportion(args.baseline, m, args.alpha, p)
                else:
                    n = n_mean(args.baseline_mean, args.baseline_std, m, args.alpha, p)
                cells.append(f"{n:>9,}")
            except ValueError:
                cells.append(f"{'n/a':>9}")
        print(f"  {m:>+6.1%} | " + " | ".join(cells))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--test", choices=["proportion", "mean"], required=True)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--power", type=float, default=0.80)
    ap.add_argument("--mde", type=float, required=True, help="relative change, 0.20 = +20 percent")
    ap.add_argument("--variants", type=int, default=2, help="including control")
    ap.add_argument("--daily-traffic", type=int, help="eligible units per day, for run length")
    ap.add_argument("--table", action="store_true", help="print power/MDE trade-off table")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--baseline", type=float, help="control rate for --test proportion")
    ap.add_argument("--baseline-mean", type=float)
    ap.add_argument("--baseline-std", type=float)
    args = ap.parse_args()

    try:
        n = compute(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    out = {"test": args.test, "n_per_variant": n, "n_total": n * args.variants,
           "alpha": args.alpha, "power": args.power, "relative_mde": args.mde,
           "variants": args.variants}
    if args.daily_traffic and args.daily_traffic > 0:
        out["days"] = duration_days(n, args.daily_traffic, args.variants)
    if args.test == "proportion":
        out.update(baseline=args.baseline, target=round(args.baseline * (1 + args.mde), 6))
    else:
        out.update(baseline_mean=args.baseline_mean, baseline_std=args.baseline_std)

    if args.format == "json":
        print(json.dumps(out, indent=2))
        return 0
    if args.table:
        table(args)
        print()
    for key, value in out.items():
        print(f"{key}: {value}")
    if n < 100:
        print("note: n < 100 per variant; results are sensitive to outliers")
    return 0


if __name__ == "__main__":
    sys.exit(main())
