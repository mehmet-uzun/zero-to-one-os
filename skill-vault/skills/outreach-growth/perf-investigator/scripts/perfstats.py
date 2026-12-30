#!/usr/bin/env python3
"""Statistics helper for performance investigations (standard library only).

Commands
  summary FILE [--warmup K]
      n, mean, stdev, min, p50, p95, p99, max of one sample set.
  compare BEFORE AFTER [--warmup K] [--alpha 0.05] [--higher-is-better]
      Welch's t-test (two-sided), percent change of mean and p50, effect size.
      Lower is better unless --higher-is-better (throughput).
  growth FILE [--warmup K] [--unit bytes]
      Memory or handle growth per iteration by least squares, R^2 and a plateau check.

Input: numbers separated by whitespace, commas or newlines; '#' starts a comment; '-' reads stdin.
For growth, a line may hold "iteration value"; otherwise line order is the iteration.
Add --json for machine-readable output.

Examples
  python3 perfstats.py summary --warmup 2 before.txt
  python3 perfstats.py compare --warmup 2 before.txt after.txt
  python3 perfstats.py growth --warmup 10 --unit bytes rss.txt
"""
import argparse
import json
import math
import re
import statistics
import sys

NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def parse_values(text):
    vals = []
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        vals.extend(float(x) for x in NUM.findall(line))
    return vals


def parse_points(text):
    pts = []
    i = 0
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        nums = [float(x) for x in NUM.findall(line)]
        if not nums:
            continue
        if len(nums) >= 2:
            pts.append((nums[0], nums[1]))
        else:
            pts.append((float(i), nums[0]))
        i += 1
    return pts


def percentile(sorted_vals, q):
    """Linear interpolation between closest ranks (q in 0..100)."""
    if not sorted_vals:
        return float("nan")
    k = (len(sorted_vals) - 1) * q / 100.0
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return sorted_vals[int(k)]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def summarize(vals):
    s = sorted(vals)
    n = len(s)
    return {
        "n": n,
        "mean": statistics.fmean(s) if n else float("nan"),
        "stdev": statistics.stdev(s) if n > 1 else 0.0,
        "min": s[0] if n else float("nan"),
        "p50": percentile(s, 50),
        "p95": percentile(s, 95),
        "p99": percentile(s, 99),
        "max": s[-1] if n else float("nan"),
    }


def _betacf(a, b, x):
    max_iter, eps, fpmin = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > fpmin else fpmin)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > fpmin else fpmin)
        c = 1.0 + aa / c
        c = c if abs(c) > fpmin else fpmin
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > fpmin else fpmin)
        c = 1.0 + aa / c
        c = c if abs(c) > fpmin else fpmin
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    bt = math.exp(lbt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t, df):
    if math.isinf(t):
        return 0.0
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def welch(before, after):
    n1, n2 = len(before), len(after)
    m1, m2 = statistics.fmean(before), statistics.fmean(after)
    v1, v2 = statistics.variance(before), statistics.variance(after)
    se2 = v1 / n1 + v2 / n2
    if se2 == 0:
        if m1 == m2:
            return 0.0, float(n1 + n2 - 2), 1.0
        return math.copysign(float("inf"), m2 - m1), float(n1 + n2 - 2), 0.0
    t = (m2 - m1) / math.sqrt(se2)
    denom = (v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1)
    df = se2 ** 2 / denom if denom > 0 else float(n1 + n2 - 2)
    return t, df, t_two_sided_p(t, df)


def pct_change(old, new):
    if old == 0:
        return float("nan")
    return (new - old) / abs(old) * 100.0


def cmd_summary(args):
    vals = parse_values(read_text(args.file))[args.warmup:]
    if not vals:
        raise SystemExit("perfstats: no values after warm-up")
    out = summarize(vals)
    out["warmup_dropped"] = args.warmup
    if out["n"] < 5:
        out["warning"] = "fewer than 5 samples: a quick screen only; use warm-up + repeat-10 for a decision"
    return out


def cmd_compare(args):
    before = parse_values(read_text(args.before))[args.warmup:]
    after = parse_values(read_text(args.after))[args.warmup:]
    if len(before) < 2 or len(after) < 2:
        raise SystemExit("perfstats: compare needs at least 2 values on each side after warm-up")
    sb, sa = summarize(before), summarize(after)
    t, df, p = welch(before, after)
    pooled = math.sqrt((statistics.variance(before) + statistics.variance(after)) / 2.0)
    diff = sa["mean"] - sb["mean"]
    if pooled > 0:
        effect = diff / pooled
    else:
        effect = math.copysign(float("inf"), diff) if diff != 0 else 0.0
    better = (sa["mean"] > sb["mean"]) if args.higher_is_better else (sa["mean"] < sb["mean"])
    if p < args.alpha and sa["mean"] != sb["mean"]:
        verdict = "improved" if better else "regressed"
    else:
        verdict = "no significant difference"
    out = {
        "before": sb,
        "after": sa,
        "mean_change_pct": pct_change(sb["mean"], sa["mean"]),
        "p50_change_pct": pct_change(sb["p50"], sa["p50"]),
        "p95_change_pct": pct_change(sb["p95"], sa["p95"]),
        "welch_t": t,
        "df": df,
        "p_value": p,
        "alpha": args.alpha,
        "effect_size_d": effect,
        "direction": "higher is better" if args.higher_is_better else "lower is better",
        "verdict": verdict,
        "warmup_dropped": args.warmup,
    }
    if min(len(before), len(after)) < 5:
        out["warning"] = "fewer than 5 samples per side: treat the verdict as a screen, not a decision"
    return out


def linfit(pts):
    n = len(pts)
    mx = sum(x for x, _ in pts) / n
    my = sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    sxy = sum((x - mx) * (y - my) for x, y in pts)
    syy = sum((y - my) ** 2 for _, y in pts)
    slope = sxy / sxx if sxx > 0 else 0.0
    intercept = my - slope * mx
    r2 = (sxy * sxy) / (sxx * syy) if sxx > 0 and syy > 0 else (1.0 if syy == 0 else 0.0)
    return slope, intercept, r2


def cmd_growth(args):
    pts = parse_points(read_text(args.file))[args.warmup:]
    if len(pts) < 3:
        raise SystemExit("perfstats: growth needs at least 3 samples after warm-up")
    slope, intercept, r2 = linfit(pts)
    out = {
        "n": len(pts),
        "warmup_dropped": args.warmup,
        "unit": args.unit,
        "slope_per_iteration": slope,
        "r2": r2,
        "first": pts[0][1],
        "last": pts[-1][1],
        "total_growth": pts[-1][1] - pts[0][1],
    }
    plateau = False
    if len(pts) >= 6:
        half = len(pts) // 2
        s1, _, _ = linfit(pts[:half])
        s2, _, _ = linfit(pts[half:])
        out["slope_first_half"], out["slope_second_half"] = s1, s2
        plateau = s1 > 0 and s2 <= 0.1 * s1
    if slope <= 0:
        verdict = "no growth"
    elif plateau:
        verdict = "growth flattens: likely warm-up or a bounded cache, not a leak"
    elif r2 >= 0.8:
        verdict = "steady growth: leak candidate; confirm with retainer or dominator evidence"
    else:
        verdict = "noisy growth: run more iterations and force GC between samples"
    out["verdict"] = verdict
    if len(pts) < 100:
        out["warning"] = "fewer than 100 iterations: too short to call a leak"
    return out


def clean(obj):
    """Make the result strict JSON: non-finite floats become strings."""
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return str(obj)
    return obj


def fmt(v):
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return str(v)
        return "%.6g" % v
    return str(v)


def render(obj, indent=""):
    lines = []
    for k, v in obj.items():
        if isinstance(v, dict):
            lines.append("%s%s:" % (indent, k))
            lines.extend(render(v, indent + "  "))
        else:
            lines.append("%s%s: %s" % (indent, k, fmt(v)))
    return lines


def main(argv):
    p = argparse.ArgumentParser(prog="perfstats.py", description="Statistics for performance measurements.")
    p.add_argument("--json", action="store_true", help="print JSON (also accepted after the command)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("summary", help="describe one sample set")
    s.add_argument("file")
    s.add_argument("--warmup", type=int, default=0, help="drop the first K values")
    s.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="print JSON")

    c = sub.add_parser("compare", help="before/after with Welch's t-test")
    c.add_argument("before")
    c.add_argument("after")
    c.add_argument("--warmup", type=int, default=0, help="drop the first K values of each file")
    c.add_argument("--alpha", type=float, default=0.05)
    c.add_argument("--higher-is-better", action="store_true", help="for throughput-style metrics")
    c.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="print JSON")

    g = sub.add_parser("growth", help="growth per iteration and plateau check")
    g.add_argument("file")
    g.add_argument("--warmup", type=int, default=0, help="drop the first K samples")
    g.add_argument("--unit", default="units", help="label for the values, for example bytes or MB")
    g.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="print JSON")

    args = p.parse_args(argv)
    if getattr(args, "warmup", 0) < 0:
        raise SystemExit("perfstats: --warmup must be 0 or more")
    out = {"summary": cmd_summary, "compare": cmd_compare, "growth": cmd_growth}[args.cmd](args)
    if args.json:
        print(json.dumps(clean(out), indent=2))
    else:
        print("\n".join(render(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
