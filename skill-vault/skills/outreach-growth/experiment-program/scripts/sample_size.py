#!/usr/bin/env python3
"""Sample size and duration for a two-variant conversion test (stdlib only).

Two-proportion z-test, two-tailed, relative MDE, Bonferroni option for A/B/n.

  python3 sample_size.py --baseline 0.05 --mde 0.20
  python3 sample_size.py --baseline 0.05 --mde 0.20 --daily-traffic 2000 --variants 3 --json
"""
import argparse
import json
import math
import sys
from statistics import NormalDist


def calculate(baseline, mde, alpha=0.05, power=0.80, variants=2):
    p1 = baseline
    p2 = baseline * (1 + mde)
    if not 0 < p1 < 1:
        raise ValueError("baseline must be in (0,1)")
    if not 0 < p2 < 1:
        raise ValueError("baseline*(1+mde)=%.4f is outside (0,1); lower mde" % p2)
    if variants < 2:
        raise ValueError("variants must be >= 2")
    comparisons = variants - 1  # each treatment against control
    a = alpha / comparisons      # Bonferroni across treatment arms
    nd = NormalDist()
    z_a = nd.inv_cdf(1 - a / 2)
    z_b = nd.inv_cdf(power)
    n = math.ceil(((z_a + z_b) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2))) / (p2 - p1) ** 2)
    return {
        "inputs": {"baseline": p1, "mde_relative": mde, "variant_rate": round(p2, 6),
                   "alpha": alpha, "alpha_per_comparison": round(a, 6), "power": power,
                   "variants": variants},
        "per_variant": n,
        "total": n * variants,
        "assumptions": ["two-tailed two-proportion z-test", "fixed horizon (no peeking)",
                        "independent units", "binary outcome"],
    }


def add_duration(res, daily_traffic, exposure=1.0):
    eff = daily_traffic * exposure
    days = math.ceil(res["total"] / eff)
    days = max(days, 7)  # always cover at least one full weekly cycle
    res["duration"] = {"daily_eligible_traffic": daily_traffic, "exposure": exposure,
                       "days": days, "weeks": round(days / 7, 1),
                       "note": "minimum 7 days; round up to whole weeks; add 10-20% buffer"}
    d = days
    res["feasibility"] = ("easy" if d < 14 else "feasible" if d <= 30 else
                          "acceptable for high-impact tests" if d <= 60 else
                          "too long: raise MDE, test upstream, or decide without a test")
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", type=float, required=True, help="baseline rate, e.g. 0.05")
    ap.add_argument("--mde", type=float, required=True, help="relative lift to detect, e.g. 0.20")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--power", type=float, default=0.80)
    ap.add_argument("--variants", type=int, default=2, help="including control")
    ap.add_argument("--daily-traffic", type=int, help="eligible units per day, all variants")
    ap.add_argument("--exposure", type=float, default=1.0, help="share of traffic in the test")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        r = calculate(a.baseline, a.mde, a.alpha, a.power, a.variants)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if a.daily_traffic:
        add_duration(r, a.daily_traffic, a.exposure)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print("per variant: %d   total: %d" % (r["per_variant"], r["total"]))
        if "duration" in r:
            print("duration: %d days (~%s weeks), %s" % (r["duration"]["days"], r["duration"]["weeks"], r["feasibility"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
