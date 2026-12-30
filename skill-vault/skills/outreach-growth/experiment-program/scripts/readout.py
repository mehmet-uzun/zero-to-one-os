#!/usr/bin/env python3
"""Experiment readout (stdlib only): SRM check, two-proportion test with CI,
Bonferroni / Benjamini-Hochberg correction, and a bootstrap CI for continuous metrics.

  # conversion metric: control first, then each treatment
  python3 readout.py srm --counts 10120 9880
  python3 readout.py rate --control 5000:250 --variant 5010:290 [--variant 5005:270] --min-lift 0.05
  python3 readout.py mean --control values_a.txt --variant values_b.txt   # one number per line

Always run `srm` first: if it fails, stop and fix assignment before reading effects.
"""
import argparse
import json
import math
import random
import sys
from statistics import NormalDist

ND = NormalDist()


def chi2_sf(x, k):
    """Survival function of chi-square with k dof (regularized upper gamma)."""
    if x <= 0:
        return 1.0
    a, x2 = k / 2.0, x / 2.0
    if x2 < a + 1:  # series for lower gamma
        term = s = 1.0 / a
        n = a
        while abs(term) > 1e-12 * abs(s):
            n += 1
            term *= x2 / n
            s += term
        p = s * math.exp(-x2 + a * math.log(x2) - math.lgamma(a))
        return max(0.0, 1.0 - p)
    b = x2 + 1 - a  # continued fraction for upper gamma
    c = 1e300
    d = 1.0 / b
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-12:
            break
    return h * math.exp(-x2 + a * math.log(x2) - math.lgamma(a))


def srm(counts, expected=None):
    total = sum(counts)
    k = len(counts)
    exp = expected or [1.0 / k] * k
    s = sum(exp)
    exp = [e / s * total for e in exp]
    chi = sum((o - e) ** 2 / e for o, e in zip(counts, exp))
    p = chi2_sf(chi, k - 1)
    return {"counts": counts, "chi2": round(chi, 4), "p": p,
            "verdict": "SRM: STOP, assignment is broken (p<0.001)" if p < 0.001 else "ok"}


def two_prop(n1, x1, n2, x2, alpha):
    p1, p2 = x1 / n1, x2 / n2
    pool = (x1 + x2) / (n1 + n2)
    se0 = math.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se0 if se0 else 0.0
    p = 2 * (1 - ND.cdf(abs(z)))
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    zc = ND.inv_cdf(1 - alpha / 2)
    return {"control_rate": p1, "variant_rate": p2, "abs_diff": p2 - p1,
            "rel_lift": (p2 - p1) / p1 if p1 else None,
            "ci_abs": [p2 - p1 - zc * se, p2 - p1 + zc * se], "z": z, "p": p}


def adjust(ps, method):
    m = len(ps)
    if method == "bonferroni":
        return [min(1.0, p * m) for p in ps]
    order = sorted(range(m), key=lambda i: ps[i])
    adj = [0.0] * m
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, ps[i] * m / rank)
        adj[i] = prev
    return adj


def parse_arm(s):
    n, x = s.split(":")
    n, x = int(n), int(x)
    if not 0 <= x <= n or n == 0:
        raise SystemExit("bad arm %r: need n:conversions with 0<=conversions<=n" % s)
    return n, x


def cmd_rate(a):
    n1, x1 = parse_arm(a.control)
    arms = [parse_arm(v) for v in a.variant]
    out = {"srm": srm([n1] + [n for n, _ in arms]), "comparisons": []}
    if out["srm"]["p"] < 0.001:
        out["decision"] = "blocked: SRM failure, do not read effects"
        print(json.dumps(out, indent=2))
        return 1
    for i, (n2, x2) in enumerate(arms, 1):
        out["comparisons"].append(two_prop(n1, x1, n2, x2, a.alpha))
    adj = adjust([c["p"] for c in out["comparisons"]], a.correction)
    for c, pa in zip(out["comparisons"], adj):
        c["p_adjusted"] = pa
        lift = c["rel_lift"] or 0
        if pa < a.alpha and lift >= a.min_lift:
            c["verdict"] = "winner (significant and lift >= min-lift)"
        elif pa < a.alpha and lift <= -a.min_lift:
            c["verdict"] = "loser: keep control"
        elif pa < a.alpha:
            c["verdict"] = "significant but below min-lift: not worth shipping"
        else:
            c["verdict"] = "inconclusive: more data or a bolder variant"
    print(json.dumps(out, indent=2))
    return 0


def read_nums(path):
    with open(path) as f:
        return [float(l) for l in f if l.strip()]


def cmd_mean(a):
    c, v = read_nums(a.control), read_nums(a.variant)
    rnd = random.Random(a.seed)
    diffs = []
    for _ in range(a.iterations):
        mc = sum(rnd.choices(c, k=len(c))) / len(c)
        mv = sum(rnd.choices(v, k=len(v))) / len(v)
        diffs.append(mv - mc)
    diffs.sort()
    lo = diffs[int(a.alpha / 2 * len(diffs))]
    hi = diffs[int((1 - a.alpha / 2) * len(diffs)) - 1]
    mc, mv = sum(c) / len(c), sum(v) / len(v)
    out = {"control_mean": mc, "variant_mean": mv, "diff": mv - mc,
           "rel_lift": (mv - mc) / mc if mc else None, "bootstrap_ci": [lo, hi],
           "excludes_zero": lo > 0 or hi < 0,
           "note": "skewed metrics: also report the median and check the top 1% of values"}
    print(json.dumps(out, indent=2))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("srm")
    s.add_argument("--counts", type=int, nargs="+", required=True)
    s.add_argument("--expected", type=float, nargs="+", help="planned allocation weights")
    r = sub.add_parser("rate")
    r.add_argument("--control", required=True, help="n:conversions")
    r.add_argument("--variant", action="append", required=True, help="n:conversions, repeatable")
    r.add_argument("--alpha", type=float, default=0.05)
    r.add_argument("--min-lift", type=float, default=0.0, help="relative lift required to ship")
    r.add_argument("--correction", choices=["bonferroni", "bh"], default="bonferroni")
    m = sub.add_parser("mean")
    m.add_argument("--control", required=True)
    m.add_argument("--variant", required=True)
    m.add_argument("--alpha", type=float, default=0.05)
    m.add_argument("--iterations", type=int, default=2000)
    m.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    if a.cmd == "srm":
        res = srm(a.counts, a.expected)
        print(json.dumps(res, indent=2))
        return 1 if res["p"] < 0.001 else 0
    return cmd_rate(a) if a.cmd == "rate" else cmd_mean(a)


if __name__ == "__main__":
    sys.exit(main())
