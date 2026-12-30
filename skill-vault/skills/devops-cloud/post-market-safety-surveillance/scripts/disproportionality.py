#!/usr/bin/env python3
"""Disproportionality statistics from a 2x2 table of spontaneous reports.

  a = reports with drug X and event Y     b = drug X, any other event
  c = other drugs with event Y            d = other drugs, other events

Usage:
  python3 disproportionality.py --a 30 --b 970 --c 200 --d 98800 [--severity fatal] [--json]

Outputs PRR, ROR (95% CI), chi-squared (Yates), IC (simple shrinkage form), signal flags
and the optional signal score = PRR x severity weight x log10(a + 1).
Standard library only. Hypothesis-generating output; reports are not incidence.
"""
import argparse
import json
import math
import sys

SEVERITY = {"fatal": 10, "life-threatening": 8, "hospitalization": 5, "disability": 5,
            "other-serious": 3, "non-serious": 1}


def stats(a, b, c, d):
    if min(a, b, c, d) < 0 or a + b == 0 or c + d == 0:
        raise ValueError("counts must be non-negative and both margins non-empty")
    n = a + b + c + d
    prr = (a / (a + b)) / (c / (c + d)) if c > 0 else float("inf")
    out = {"a": a, "b": b, "c": c, "d": d, "N": n, "PRR": prr}
    if a > 0 and c > 0:
        se = math.sqrt(1 / a - 1 / (a + b) + 1 / c - 1 / (c + d))
        out["PRR_ci95"] = [math.exp(math.log(prr) - 1.96 * se), math.exp(math.log(prr) + 1.96 * se)]
    if min(a, b, c, d) > 0:
        ror = (a * d) / (b * c)
        se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
        out["ROR"] = ror
        out["ROR_ci95"] = [math.exp(math.log(ror) - 1.96 * se), math.exp(math.log(ror) + 1.96 * se)]
    # chi-squared with Yates correction
    num = n * (abs(a * d - b * c) - n / 2) ** 2
    den = (a + b) * (c + d) * (a + c) * (b + d)
    out["chi2"] = num / den if den else float("nan")
    expected = (a + b) * (a + c) / n
    out["IC"] = math.log2((a + 0.5) / (expected + 0.5))
    ci = out.get("PRR_ci95")
    out["signal"] = bool(prr >= 2 and a >= 3 and out["chi2"] >= 4)
    out["signal_strong"] = bool(prr >= 3 and a >= 10 and out["chi2"] >= 10 and ci and ci[0] > 1)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in "abcd":
        p.add_argument("--" + k, type=int, required=True)
    p.add_argument("--severity", choices=sorted(SEVERITY))
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        r = stats(args.a, args.b, args.c, args.d)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if args.severity:
        r["signal_score"] = r["PRR"] * SEVERITY[args.severity] * math.log10(args.a + 1)
    if args.json:
        print(json.dumps(r, indent=2))
    else:
        for k, v in r.items():
            print("%-12s %s" % (k, v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
