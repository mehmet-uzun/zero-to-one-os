#!/usr/bin/env python3
"""Read out a two-variant conversion experiment: effect, CI, significance, SRM and a ship/iterate/kill call.

Stdlib only. Compares the observed effect with the pre-registered MDE, not only with zero.

Example:
  python3 experiment_readout.py --control-n 4500 --control-conv 540 \
      --variant-n 4480 --variant-conv 610 --mde 0.02 --mde-type absolute --planned-n 4439
"""

import argparse
import math
import statistics
import sys

ND = statistics.NormalDist()


def srm_p_value(n_a, n_b, expected_a):
    """Chi-square (1 df) p-value for the observed split against the expected split."""
    total = n_a + n_b
    exp_a, exp_b = total * expected_a, total * (1 - expected_a)
    chi2 = (n_a - exp_a) ** 2 / exp_a + (n_b - exp_b) ** 2 / exp_b
    return math.erfc(math.sqrt(chi2 / 2.0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--control-n", type=int, required=True)
    ap.add_argument("--control-conv", type=int, required=True, help="conversions in control")
    ap.add_argument("--variant-n", type=int, required=True)
    ap.add_argument("--variant-conv", type=int, required=True, help="conversions in variant")
    ap.add_argument("--mde", type=float, required=True, help="pre-registered minimum effect worth acting on")
    ap.add_argument("--mde-type", choices=["absolute", "relative"], default="absolute")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--expected-split", type=float, default=0.5, help="expected control share of traffic")
    ap.add_argument("--planned-n", type=int, default=0, help="pre-registered sample size per group")
    ap.add_argument("--looks", type=int, default=1, help="how many times results were examined (Bonferroni)")
    a = ap.parse_args()

    for name, n, c in (("control", a.control_n, a.control_conv), ("variant", a.variant_n, a.variant_conv)):
        if n <= 0 or not 0 <= c <= n:
            print(f"Error: invalid {name} counts", file=sys.stderr)
            return 1

    p1, p2 = a.control_conv / a.control_n, a.variant_conv / a.variant_n
    diff = p2 - p1
    alpha = a.alpha / max(1, a.looks)
    se_unpooled = math.sqrt(p1 * (1 - p1) / a.control_n + p2 * (1 - p2) / a.variant_n)
    z_crit = ND.inv_cdf(1 - alpha / 2)
    lo, hi = diff - z_crit * se_unpooled, diff + z_crit * se_unpooled
    pooled = (a.control_conv + a.variant_conv) / (a.control_n + a.variant_n)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / a.control_n + 1 / a.variant_n))
    z = diff / se_pooled if se_pooled > 0 else 0.0
    p_val = 2 * (1 - ND.cdf(abs(z)))
    mde_abs = a.mde if a.mde_type == "absolute" else p1 * a.mde
    srm_p = srm_p_value(a.control_n, a.variant_n, a.expected_split)

    print(f"control:  {a.control_conv}/{a.control_n} = {p1:.4%}")
    print(f"variant:  {a.variant_conv}/{a.variant_n} = {p2:.4%}")
    print(f"effect:   {diff:+.4%} absolute, {diff / p1:+.1%} relative" if p1 > 0 else f"effect: {diff:+.4%} absolute")
    print(f"CI:       [{lo:+.4%}, {hi:+.4%}] at alpha {alpha:.4f}" + (f" (Bonferroni over {a.looks} looks)" if a.looks > 1 else ""))
    print(f"p-value:  {p_val:.4f} (two-sided, pooled z = {z:.2f}; compare with alpha {alpha:.4f})")
    print(f"MDE:      {mde_abs:+.4%} absolute")
    print(f"SRM:      p = {srm_p:.4g} against expected split {a.expected_split:.0%}/{1 - a.expected_split:.0%}")

    warnings = []
    if srm_p < 0.001:
        warnings.append("SAMPLE RATIO MISMATCH: assignment or logging is broken; do not trust this readout")
    if a.looks > 1:
        warnings.append(f"{a.looks} looks at the data: alpha was divided by {a.looks}; peeking at a fixed-horizon test inflates false positives")
    if a.planned_n and min(a.control_n, a.variant_n) < a.planned_n:
        warnings.append(f"under the pre-registered sample ({min(a.control_n, a.variant_n)} < {a.planned_n} per group): a final decision is premature")
    for w in warnings:
        print("WARNING:  " + w)

    if srm_p < 0.001:
        call = "INVALID: fix assignment or instrumentation and rerun"
    elif hi < 0:
        call = "KILL: the variant is harmful (CI entirely below zero)"
    elif lo > 0 and diff >= mde_abs:
        call = "SHIP candidate: significant and the point estimate clears the MDE (check guardrails first)"
    elif lo > 0:
        call = "ITERATE: significant but below the MDE; ship only if cost is trivial and guardrails are clean"
    elif hi < mde_abs:
        call = "KILL or rethink: an effect worth acting on is ruled out by the CI"
    else:
        call = "INCONCLUSIVE: CI spans zero and still allows an effect >= MDE; extend only if the pre-registered sample is not reached, otherwise iterate"
    print("CALL:     " + call)
    print("Guardrail metrics are not evaluated here: check them before acting on the call.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
