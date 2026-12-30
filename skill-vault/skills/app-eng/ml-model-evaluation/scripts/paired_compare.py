#!/usr/bin/env python3
"""Paired comparison of two models scored on the SAME held-out rows (standard library only).

Input CSV columns: y_true, pred_a, pred_b (optional: segment).
  --task classification : exact McNemar test on the discordant pairs plus accuracy difference.
  --task regression     : paired bootstrap of the mean absolute error difference (A minus B).
Both report the point difference, a 95 percent interval and a plain verdict. A p-value or
interval that excludes zero is statistical evidence only; judge practical significance,
cost and latency separately. Per-segment results are printed when a segment column exists.

Usage:
  python3 paired_compare.py preds.csv --task classification
  python3 paired_compare.py preds.csv --task regression --boot 5000 --seed 7
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from collections import defaultdict


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact binomial p-value for b vs c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def classification(rows):
    a_ok = [r["y_true"] == r["pred_a"] for r in rows]
    b_ok = [r["y_true"] == r["pred_b"] for r in rows]
    b01 = sum(1 for x, y in zip(a_ok, b_ok) if x and not y)  # A right, B wrong
    c10 = sum(1 for x, y in zip(a_ok, b_ok) if not x and y)  # A wrong, B right
    n = len(rows)
    diff = (sum(a_ok) - sum(b_ok)) / n
    return {"n": n, "acc_a": sum(a_ok) / n, "acc_b": sum(b_ok) / n, "diff_a_minus_b": diff,
            "a_only_right": b01, "b_only_right": c10, "p_mcnemar_exact": mcnemar_exact(b01, c10)}


def regression(rows, boot, seed):
    diffs = [abs(float(r["y_true"]) - float(r["pred_a"])) - abs(float(r["y_true"]) - float(r["pred_b"]))
             for r in rows]
    n = len(diffs)
    rng = random.Random(seed)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(boot))
    lo, hi = means[int(0.025 * boot)], means[int(0.975 * boot) - 1]
    mae_a = sum(abs(float(r["y_true"]) - float(r["pred_a"])) for r in rows) / n
    mae_b = sum(abs(float(r["y_true"]) - float(r["pred_b"])) for r in rows) / n
    return {"n": n, "mae_a": mae_a, "mae_b": mae_b, "diff_a_minus_b": sum(diffs) / n,
            "ci95": (lo, hi)}


def verdict(res, task):
    if task == "classification":
        sig = res["p_mcnemar_exact"] < 0.05
        better = "A" if res["diff_a_minus_b"] > 0 else "B"
    else:
        sig = not (res["ci95"][0] <= 0 <= res["ci95"][1])
        better = "A" if res["diff_a_minus_b"] < 0 else "B"
    return f"{better} is better and the difference is distinguishable from noise" if sig \
        else "no reliable difference on this sample"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--task", choices=["classification", "regression"], required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    with open(args.csv, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    need = {"y_true", "pred_a", "pred_b"}
    if not rows or not need <= set(rows[0]):
        print(f"error: need columns {sorted(need)} and at least one row", file=sys.stderr)
        return 1
    groups = defaultdict(list)
    for r in rows:
        groups[r.get("segment") or "_all"].append(r)
    groups = {"all": rows, **{k: v for k, v in groups.items() if k != "_all"}}
    for name, g in groups.items():
        res = classification(g) if args.task == "classification" else regression(g, args.boot, args.seed)
        print(f"[{name}] " + ", ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}"
                                       for k, v in res.items()))
        print(f"[{name}] verdict: {verdict(res, args.task)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
