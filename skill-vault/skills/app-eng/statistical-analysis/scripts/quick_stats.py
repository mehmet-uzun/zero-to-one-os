#!/usr/bin/env python3
"""Dependency-free fallback calculators (Python standard library only).

Use when scipy, statsmodels or pingouin are not installed, for quick checks of
summary numbers, or to cross-check a library result. Not a replacement for the
assumption checks and diagnostics in the main workflow.

Subcommands
  ztest   two-proportion z-test (pooled SE for the test, unpooled SE for the CI), Cohen's h
  ttest   Welch's t-test from summary statistics, t-based CI, Cohen's d and Hedges' g
  chi2    goodness of fit (--observed/--expected) or independence (--table "a,b;c,d"), Cramer's V
  srm     sample-ratio-mismatch check (chi-square goodness of fit, strict default alpha 0.001)
  ci      Wilson score interval for a proportion, t interval for a mean

Examples
  python3 quick_stats.py ztest --control-n 5000 --control-x 250 --treatment-n 5000 --treatment-x 310
  python3 quick_stats.py ttest --control-mean 42.3 --control-std 18.1 --control-n 800 \
      --treatment-mean 46.1 --treatment-std 19.4 --treatment-n 820
  python3 quick_stats.py chi2 --table "30,70;45,55"
  python3 quick_stats.py srm --counts "5012,4890" --split "0.5,0.5"
  python3 quick_stats.py ci --type proportion --n 1200 --x 96
Output is JSON. Statistical significance and practical significance are separate
questions: always read the effect size and interval, not only the p-value.
"""

from __future__ import annotations

import argparse
import json
import math
import sys


# ---- distributions -------------------------------------------------------

def norm_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def _bisect(f, lo: float, hi: float, target: float, iters: int = 200) -> float:
    for _ in range(iters):
        mid = (lo + hi) / 2.0
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def norm_ppf(p: float) -> float:
    return _bisect(norm_cdf, -12.0, 12.0, p)


def _betacf(a: float, b: float, x: float) -> float:
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = tiny if abs(d) < tiny else d
    d = 1.0 / d
    h = d
    for m in range(1, 500):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    front = math.exp(ln_front)
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_cdf(t: float, df: float) -> float:
    x = df / (df + t * t)
    tail = 0.5 * betainc(df / 2.0, 0.5, x)
    return 1.0 - tail if t > 0 else tail


def t_ppf(p: float, df: float) -> float:
    return _bisect(lambda v: t_cdf(v, df), -200.0, 200.0, p)


def gammainc_lower(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a, x)."""
    if x <= 0.0:
        return 0.0
    if x < a + 1.0:
        ap, total, delta = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1.0
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 1e-15:
                break
        return total * math.exp(-x + a * math.log(x) - math.lgamma(a))
    tiny = 1e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return 1.0 - math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(x: float, df: int) -> float:
    return 1.0 - gammainc_lower(df / 2.0, x / 2.0)


# ---- effect sizes --------------------------------------------------------

def label(value: float, kind: str) -> str:
    cuts = {"h": (0.2, 0.5, 0.8), "d": (0.2, 0.5, 0.8), "v": (0.1, 0.3, 0.5)}[kind]
    v = abs(value)
    return "negligible" if v < cuts[0] else "small" if v < cuts[1] else "medium" if v < cuts[2] else "large"


def need(args, *names):
    for n in names:
        if getattr(args, n) is None:
            sys.exit(f"error: --{n.replace('_', '-')} is required")


# ---- tests ---------------------------------------------------------------

def ztest(a) -> dict:
    need(a, "control_n", "control_x", "treatment_n", "treatment_x")
    cn, cx, tn, tx = a.control_n, a.control_x, a.treatment_n, a.treatment_x
    if min(cn, tn) <= 0 or not (0 <= cx <= cn and 0 <= tx <= tn):
        sys.exit("error: need 0 <= x <= n and n > 0")
    pc, pt = cx / cn, tx / tn
    pool = (cx + tx) / (cn + tn)
    se = math.sqrt(pool * (1 - pool) * (1 / cn + 1 / tn))
    if se == 0:
        sys.exit("error: zero standard error (all or no conversions)")
    z = (pt - pc) / se
    p = 2 * (1 - norm_cdf(abs(z)))
    se_u = math.sqrt(pc * (1 - pc) / cn + pt * (1 - pt) / tn)
    zc = norm_ppf(1 - a.alpha / 2)
    h = 2 * math.asin(math.sqrt(pt)) - 2 * math.asin(math.sqrt(pc))
    warn = [] if min(cn * pc, cn * (1 - pc), tn * pt, tn * (1 - pt)) >= 5 else ["expected counts below 5: normal approximation unreliable, use an exact test"]
    return {
        "test": "two-proportion z-test", "control_rate": pc, "treatment_rate": pt,
        "difference": pt - pc, "relative_lift_pct": (pt - pc) / pc * 100 if pc else None,
        "z": z, "p_value": p, "alpha": a.alpha, "significant": p < a.alpha,
        "ci_difference": [pt - pc - zc * se_u, pt - pc + zc * se_u],
        "effect_size": {"cohens_h": h, "label": label(h, "h")}, "warnings": warn,
    }


def ttest(a) -> dict:
    need(a, "control_mean", "control_std", "control_n", "treatment_mean", "treatment_std", "treatment_n")
    m1, s1, n1, m2, s2, n2 = a.control_mean, a.control_std, a.control_n, a.treatment_mean, a.treatment_std, a.treatment_n
    if n1 < 2 or n2 < 2:
        sys.exit("error: each group needs n >= 2")
    v1, v2 = s1 ** 2 / n1, s2 ** 2 / n2
    se = math.sqrt(v1 + v2)
    if se == 0:
        sys.exit("error: zero standard error")
    t = (m2 - m1) / se
    df = (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))
    p = 2 * (1 - t_cdf(abs(t), df))
    tc = t_ppf(1 - a.alpha / 2, df)
    sp = math.sqrt(((n1 - 1) * s1 ** 2 + (n2 - 1) * s2 ** 2) / (n1 + n2 - 2))
    d = (m2 - m1) / sp if sp else 0.0
    g = d * (1 - 3 / (4 * (n1 + n2) - 9))
    return {
        "test": "Welch t-test", "difference": m2 - m1, "t": t, "df": df, "p_value": p,
        "alpha": a.alpha, "significant": p < a.alpha,
        "ci_difference": [m2 - m1 - tc * se, m2 - m1 + tc * se],
        "effect_size": {"cohens_d": d, "hedges_g": g, "label": label(d, "d")},
        "warnings": ["small groups or heavy tails (revenue-like metrics): check the distribution, consider a rank test or bootstrap"] if min(n1, n2) < 30 else [],
    }


def chi2(a) -> dict:
    if a.table:
        rows = [[float(x) for x in r.split(",")] for r in a.table.split(";")]
        if len({len(r) for r in rows}) != 1 or len(rows) < 2 or len(rows[0]) < 2:
            sys.exit("error: --table must be a rectangular table with at least 2 rows and 2 columns")
        rt = [sum(r) for r in rows]
        ct = [sum(r[j] for r in rows) for j in range(len(rows[0]))]
        n = sum(rt)
        exp = [[rt[i] * ct[j] / n for j in range(len(ct))] for i in range(len(rt))]
        stat = sum((rows[i][j] - exp[i][j]) ** 2 / exp[i][j] for i in range(len(rt)) for j in range(len(ct)))
        df = (len(rt) - 1) * (len(ct) - 1)
        k = min(len(rt), len(ct))
        v = math.sqrt(stat / (n * (k - 1)))
        low = sum(1 for r in exp for e in r if e < 5)
        return {
            "test": "chi-square test of independence (no continuity correction)", "chi2": stat, "df": df,
            "p_value": chi2_sf(stat, df), "alpha": a.alpha, "significant": chi2_sf(stat, df) < a.alpha,
            "effect_size": {"cramers_v": v, "label": label(v, "v")},
            "warnings": [f"{low} cells with expected count below 5: use Fisher's exact test or merge categories"] if low else [],
        }
    need(a, "observed", "expected")
    o = [float(x) for x in a.observed.split(",")]
    e = [float(x) for x in a.expected.split(",")]
    if len(o) != len(e) or len(o) < 2 or any(x <= 0 for x in e):
        sys.exit("error: observed and expected need equal length (>= 2) and positive expected counts")
    stat = sum((x - y) ** 2 / y for x, y in zip(o, e))
    df = len(o) - 1
    n = sum(o)
    v = math.sqrt(stat / (n * (len(o) - 1)))
    return {
        "test": "chi-square goodness of fit", "chi2": stat, "df": df, "p_value": chi2_sf(stat, df),
        "alpha": a.alpha, "significant": chi2_sf(stat, df) < a.alpha,
        "effect_size": {"cramers_v": v, "label": label(v, "v")},
        "warnings": ["some expected counts below 5: approximation unreliable"] if any(x < 5 for x in e) else [],
    }


def srm(a) -> dict:
    need(a, "counts", "split")
    c = [float(x) for x in a.counts.split(",")]
    s = [float(x) for x in a.split.split(",")]
    if len(c) != len(s) or abs(sum(s) - 1.0) > 1e-6:
        sys.exit("error: --split must match --counts and sum to 1")
    n = sum(c)
    exp = [n * x for x in s]
    stat = sum((x - y) ** 2 / y for x, y in zip(c, exp))
    p = chi2_sf(stat, len(c) - 1)
    return {
        "test": "sample ratio mismatch (chi-square goodness of fit)", "chi2": stat, "df": len(c) - 1,
        "p_value": p, "threshold": a.srm_alpha, "mismatch": p < a.srm_alpha,
        "action": "do not read the experiment results until the assignment or logging cause is found" if p < a.srm_alpha else "no evidence of mismatch",
    }


def ci(a) -> dict:
    conf = 1 - a.alpha
    if a.type == "proportion":
        need(a, "n", "x")
        z = norm_ppf(1 - a.alpha / 2)
        p = a.x / a.n
        den = 1 + z * z / a.n
        centre = (p + z * z / (2 * a.n)) / den
        half = z * math.sqrt(p * (1 - p) / a.n + z * z / (4 * a.n * a.n)) / den
        return {"method": "Wilson score interval", "confidence": conf, "estimate": p, "interval": [centre - half, centre + half]}
    need(a, "n", "mean", "std")
    tc = t_ppf(1 - a.alpha / 2, a.n - 1)
    half = tc * a.std / math.sqrt(a.n)
    return {"method": "t interval", "confidence": conf, "estimate": a.mean, "interval": [a.mean - half, a.mean + half]}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("ztest", "ttest", "chi2", "srm", "ci"):
        sp = sub.add_parser(name)
        sp.add_argument("--alpha", type=float, default=0.05)
        sp.add_argument("--control-n", type=int)
        sp.add_argument("--control-x", type=int)
        sp.add_argument("--treatment-n", type=int)
        sp.add_argument("--treatment-x", type=int)
        sp.add_argument("--control-mean", type=float)
        sp.add_argument("--control-std", type=float)
        sp.add_argument("--treatment-mean", type=float)
        sp.add_argument("--treatment-std", type=float)
        sp.add_argument("--observed")
        sp.add_argument("--expected")
        sp.add_argument("--table", help='rows separated by ";", cells by ","')
        sp.add_argument("--counts")
        sp.add_argument("--split")
        sp.add_argument("--srm-alpha", type=float, default=0.001)
        sp.add_argument("--type", choices=["proportion", "mean"], default="proportion")
        sp.add_argument("--n", type=int)
        sp.add_argument("--x", type=int)
        sp.add_argument("--mean", type=float)
        sp.add_argument("--std", type=float)
    a = p.parse_args()
    result = {"ztest": ztest, "ttest": ttest, "chi2": chi2, "srm": srm, "ci": ci}[a.cmd](a)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
