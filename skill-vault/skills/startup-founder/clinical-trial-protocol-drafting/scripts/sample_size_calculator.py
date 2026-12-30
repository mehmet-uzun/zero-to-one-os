#!/usr/bin/env python3
"""Closed-form sample-size calculator for clinical trial protocols (standard library only).

Modes (all two-arm, superiority, normal approximation):
  two-proportion  binary endpoint (response rate)
  two-mean        continuous endpoint (z-based; t-based texts give about one more per arm)
  survival        time-to-event endpoint, Schoenfeld events, total N = events / event-rate

Common options: --alpha (two-sided by default, --one-sided to change), --power,
--ratio (n_treatment / n_control, default 1), --dropout (fraction lost, inflates N).

Every effect-size input must come from precedent data or a feasibility assessment,
cited in the protocol. The script computes; it never supplies assumptions.

Usage:
  python3 sample_size_calculator.py two-proportion --p1 0.3 --p2 0.5
  python3 sample_size_calculator.py two-mean --mean-diff 0.5 --sd 1.0 --dropout 0.1
  python3 sample_size_calculator.py survival --hr 0.7 --event-rate 0.6
  python3 sample_size_calculator.py --self-test
"""

import argparse
import math
import sys
from statistics import NormalDist

_N = NormalDist()


def zq(tail_prob):
    """Upper-tail standard normal quantile: zq(0.025) = 1.95996."""
    return _N.inv_cdf(1.0 - tail_prob)


def _z_pair(alpha, power, two_sided):
    return zq(alpha / 2.0 if two_sided else alpha), zq(1.0 - power)


def _check_unit(name, v):
    if not 0.0 < v < 1.0:
        raise ValueError(f"{name} must be strictly between 0 and 1, got {v}")


def two_proportion_n(p1, p2, alpha=0.05, power=0.8, ratio=1.0, two_sided=True):
    """Per-arm sizes (n_control, n_treatment) for two independent proportions.

    Pooled variance under H0, unpooled under H1 (Fleiss, Levin and Paik, Statistical
    Methods for Rates and Proportions, 3rd ed.). Arm 1 is the control with size n1,
    arm 2 has size ratio * n1:
        n1 = [z_a*sqrt((1+1/r)*pbar*(1-pbar)) + z_b*sqrt(p1(1-p1) + p2(1-p2)/r)]^2 / (p1-p2)^2
    with pbar the size-weighted mean of p1 and p2. For r = 1 this is the textbook equal-arm formula.
    """
    _check_unit("p1", p1)
    _check_unit("p2", p2)
    if p1 == p2:
        raise ValueError("p1 and p2 must differ")
    za, zb = _z_pair(alpha, power, two_sided)
    r = ratio
    pbar = (p1 + r * p2) / (1.0 + r)
    num = (za * math.sqrt((1.0 + 1.0 / r) * pbar * (1.0 - pbar))
           + zb * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2) / r)) ** 2
    n1 = math.ceil(num / (p1 - p2) ** 2)
    return n1, math.ceil(r * n1)


def two_mean_n(mean_diff, sd, alpha=0.05, power=0.8, ratio=1.0, two_sided=True):
    """Per-arm sizes (n_control, n_treatment) for two means with common SD (Chow, Shao, Wang).

        n1 = (1 + 1/r) * (z_a + z_b)^2 * sd^2 / delta^2
    """
    if mean_diff == 0 or sd <= 0:
        raise ValueError("mean-diff must be non-zero and sd positive")
    za, zb = _z_pair(alpha, power, two_sided)
    n1 = math.ceil((1.0 + 1.0 / ratio) * (za + zb) ** 2 * sd ** 2 / mean_diff ** 2)
    return n1, math.ceil(ratio * n1)


def survival_events(hr, alpha=0.05, power=0.8, ratio=1.0, two_sided=True):
    """Required events (Schoenfeld 1983): d = (1+r)^2 / r * (z_a + z_b)^2 / ln(HR)^2."""
    if hr <= 0 or hr == 1:
        raise ValueError("hazard ratio must be positive and not equal to 1")
    za, zb = _z_pair(alpha, power, two_sided)
    return math.ceil(((1.0 + ratio) ** 2 / ratio) * (za + zb) ** 2 / math.log(hr) ** 2)


def survival_total_n(hr, event_rate, alpha=0.05, power=0.8, ratio=1.0, two_sided=True):
    """(events, total N) with total N = events / event_rate (overall probability of an event)."""
    _check_unit("event-rate", event_rate)
    d = survival_events(hr, alpha, power, ratio, two_sided)
    return d, math.ceil(d / event_rate)


def inflate(n, dropout):
    """Enroll n / (1 - dropout) to keep n evaluable subjects."""
    if not 0.0 <= dropout < 1.0:
        raise ValueError("dropout must be in [0, 1)")
    return math.ceil(n / (1.0 - dropout))


def _report_arms(label, n1, n2, args):
    total = n1 + n2
    print(f"  Evaluable per arm: control {n1}, treatment {n2}; total {total}")
    if args.dropout:
        e1, e2 = inflate(n1, args.dropout), inflate(n2, args.dropout)
        print(f"  Enroll with {args.dropout:.0%} dropout: control {e1}, treatment {e2}; total {e1 + e2}")


def _header(args, extra):
    sides = "one-sided" if args.one_sided else "two-sided"
    print(f"  alpha = {args.alpha} ({sides}), power = {args.power}, allocation ratio = {args.ratio}, {extra}")


def cmd_two_proportion(a):
    n1, n2 = two_proportion_n(a.p1, a.p2, a.alpha, a.power, a.ratio, not a.one_sided)
    print("Two-proportion comparison (control p1 vs treatment p2)")
    _header(a, f"p1 = {a.p1}, p2 = {a.p2}")
    print("  Formula: Fleiss pooled-null, unpooled-alternative normal approximation")
    _report_arms("proportion", n1, n2, a)


def cmd_two_mean(a):
    n1, n2 = two_mean_n(a.mean_diff, a.sd, a.alpha, a.power, a.ratio, not a.one_sided)
    print("Two-mean comparison")
    _header(a, f"mean_diff = {a.mean_diff}, sd = {a.sd}")
    print("  Formula: n1 = (1+1/r)(z_a+z_b)^2 sd^2 / delta^2 (z-based; a t-based check may add about 1 per arm)")
    _report_arms("mean", n1, n2, a)


def cmd_survival(a):
    d, n = survival_total_n(a.hr, a.event_rate, a.alpha, a.power, a.ratio, not a.one_sided)
    print("Time-to-event comparison (Schoenfeld)")
    _header(a, f"HR = {a.hr}, event-rate = {a.event_rate}")
    print("  Formula: d = (1+r)^2/r (z_a+z_b)^2 / ln(HR)^2 ; N = d / event-rate")
    print(f"  Required events: {d}")
    print(f"  Required total enrollment: {n}")
    if a.dropout:
        print(f"  With {a.dropout:.0%} dropout: {inflate(n, a.dropout)}")


def self_test():
    """Check each formula against independently derived reference values."""
    fails = []

    def check(name, got, want):
        ok = got == want
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: got {got}, expected {want}")
        if not ok:
            fails.append(name)

    za, zb = 1.959964, 0.841621
    # two-proportion p1=0.3, p2=0.5, equal arms: reference computed from the textbook formula
    pbar = 0.4
    want = math.ceil((za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(0.21 + 0.25)) ** 2 / 0.04)
    check("two-proportion 0.3 vs 0.5", two_proportion_n(0.3, 0.5)[0], want)
    check("two-proportion known value (93 per arm)", two_proportion_n(0.3, 0.5)[0], 93)
    # two-mean, Cohen d = 0.5: z-based 63 per arm (t-based texts quote 64)
    check("two-mean d=0.5", two_mean_n(0.5, 1.0)[0], 63)
    # survival HR 0.7: ceil(4 (za+zb)^2 / ln(0.7)^2) = 247 events
    check("survival events HR=0.7", survival_events(0.7), 247)
    # 2:1 allocation needs (1+2)^2/2 / 4 = 1.125 times the events of 1:1 before rounding
    check("survival 2:1 events", survival_events(0.7, ratio=2.0),
          math.ceil(4.5 * (za + zb) ** 2 / math.log(0.7) ** 2))
    # symmetry: a one-sided test at alpha needs the same size as two-sided at 2*alpha
    check("one-sided equals two-sided at 2*alpha", two_mean_n(0.5, 1.0, alpha=0.025, two_sided=False)[0],
          two_mean_n(0.5, 1.0, alpha=0.05, two_sided=True)[0])
    check("dropout inflation", inflate(100, 0.2), 125)
    print()
    if fails:
        print(f"SELF-TEST FAILED: {fails}")
        return 1
    print("SELF-TEST PASSED")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true", help="run the regression self-test and exit")
    sub = ap.add_subparsers(dest="mode")

    def common(p):
        p.add_argument("--alpha", type=float, default=0.05)
        p.add_argument("--power", type=float, default=0.8)
        p.add_argument("--ratio", type=float, default=1.0, help="n_treatment / n_control")
        p.add_argument("--one-sided", action="store_true", help="one-sided test (default two-sided)")
        p.add_argument("--dropout", type=float, default=0.0, help="expected fraction lost, 0 to <1")

    p = sub.add_parser("two-proportion")
    p.add_argument("--p1", type=float, required=True, help="control response rate")
    p.add_argument("--p2", type=float, required=True, help="treatment response rate")
    common(p)
    p = sub.add_parser("two-mean")
    p.add_argument("--mean-diff", type=float, required=True, help="clinically meaningful difference")
    p.add_argument("--sd", type=float, required=True, help="common standard deviation")
    common(p)
    p = sub.add_parser("survival")
    p.add_argument("--hr", type=float, required=True, help="target hazard ratio (treatment vs control)")
    p.add_argument("--event-rate", type=float, required=True,
                   help="probability an enrolled subject has the event during the study (from precedent data)")
    common(p)

    args = ap.parse_args()
    if args.self_test:
        return self_test()
    handlers = {"two-proportion": cmd_two_proportion, "two-mean": cmd_two_mean, "survival": cmd_survival}
    if args.mode not in handlers:
        ap.print_help()
        return 1
    try:
        handlers[args.mode](args)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
