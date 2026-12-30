# Experiment statistics

Primary tool: the shared ASO CLI in `aso-metadata-pack/scripts/aso_tool.py` (stdlib only):

```bash
python3 ../aso-metadata-pack/scripts/aso_tool.py sample-size --baseline 0.25 --mde 0.10 --confidence 0.90 --power 0.80 --arms 2 --daily-visitors 600
python3 ../aso-metadata-pack/scripts/aso_tool.py significance --a-conv 950 --a-n 3900 --b-conv 1060 --b-n 3900 --confidence 0.90
```

`--arms` is control plus treatments; `--daily-visitors` is the traffic entering the test per day across all arms. Use the formulas below only when that CLI is unavailable, or to explain a number. Both give the same results for the example values (3,830 per arm; z = 2.848; p = 0.0044).

All formulas compare two proportions (control versus one treatment). Inputs are fractions (0.25, not 25).

## Sample size per arm (two-sided)

```
p1 = baseline conversion rate
p2 = p1 * (1 + MDE)                      MDE = relative minimum detectable effect, e.g. 0.10
z_a = z(1 - alpha / (2 * k))             alpha = 1 - confidence; k = number of treatments (Bonferroni)
z_b = z(power)
p_bar = (p1 + p2) / 2
n = ceil( (z_a * sqrt(2 * p_bar * (1 - p_bar)) + z_b * sqrt(p1*(1-p1) + p2*(1-p2)))^2 / (p2 - p1)^2 )
```

Defaults when the user has no preference: confidence 0.90 (matches the iOS recommendation), power 0.80.

## Duration

```
days = ceil( n * (k + 1) / (daily_eligible_visitors * share_in_test) )
```

Round up to a multiple of 7, minimum 7. Compare with the platform maximum (iOS 90 days).

## Significance cross-check (pooled two-proportion z-test)

```
r1 = x1 / n1, r2 = x2 / n2             x = conversions, n = visitors
p  = (x1 + x2) / (n1 + n2)
z  = (r2 - r1) / sqrt(p * (1 - p) * (1/n1 + 1/n2))
p_value = 2 * (1 - Phi(|z|))
CI(diff) = (r2 - r1) +/- z(1 - alpha/2) * sqrt(r1(1-r1)/n1 + r2(1-r2)/n2)
```

This is a frequentist cross-check. The platform's own verdict (Bayesian on iOS, confidence intervals on Google Play) decides; record both if they disagree.

## Stdlib fallback script

Requires only `python3` (3.8+). Edit the values in the first lines, then run.

```bash
python3 - <<'EOF'
from statistics import NormalDist as N
from math import sqrt, ceil
# sample size inputs
p1, mde, conf, power, k = 0.25, 0.10, 0.90, 0.80, 1
daily, share = 600, 1.0
# observed results (set to None to skip)
x1, n1, x2, n2 = 950, 3900, 1060, 3900

alpha = 1 - conf
p2 = p1 * (1 + mde)
za, zb = N().inv_cdf(1 - alpha / (2 * k)), N().inv_cdf(power)
pb = (p1 + p2) / 2
n = ceil((za * sqrt(2 * pb * (1 - pb)) + zb * sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / (p2 - p1) ** 2)
days = max(7, ceil(ceil(n * (k + 1) / (daily * share)) / 7) * 7)
print(f"n_per_arm={n} total={n * (k + 1)} days={days}")
if x1 is not None:
    r1, r2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    z = (r2 - r1) / sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    pv = 2 * (1 - N().cdf(abs(z)))
    half = N().inv_cdf(1 - alpha / 2) * sqrt(r1 * (1 - r1) / n1 + r2 * (1 - r2) / n2)
    print(f"control={r1:.4f} treatment={r2:.4f} lift_rel={(r2 - r1) / r1:+.2%} z={z:.3f} p={pv:.4f} "
          f"ci_diff=[{r2 - r1 - half:+.4f}, {r2 - r1 + half:+.4f}]")
EOF
```

Expected output for the values above:

```
n_per_arm=3830 total=7660 days=14
control=0.2436 treatment=0.2718 lift_rel=+11.58% z=2.848 p=0.0044 ci_diff=[+0.0119, +0.0445]
```

## Reference points

| Baseline | Relative MDE | Confidence | Treatments | n per arm |
|---|---|---|---|---|
| 25% | 10% | 90% | 1 | 3,830 |
| 25% | 5% | 90% | 1 | 15,082 |
| 25% | 10% | 95% | 1 | 4,862 |
| 25% | 10% | 90% | 2 | 4,862 |
| 5% | 10% | 90% | 1 | 24,603 |

All at 80% power. Halving the MDE roughly quadruples the sample; low baselines need far more traffic. Always recompute from the real baseline.
