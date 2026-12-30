# Sample size, power and MDE

Four quantities are locked together for any test: sample size n, effect size, alpha and power (1 - beta). Fix three, solve the fourth. Everything below is a rearrangement of that identity.

## Contents
- Choosing the effect size
- Closed-form recipes and effect-size units
- Simulation when there is no formula
- Adjustments people forget
- Sensitivity analysis and reporting template
- Scripts

## Choosing the effect size

Do not invent a number. In order of preference:

1. **Smallest effect size of interest (SESOI):** the smallest effect that would change a decision or matter in practice. Anchor-based (smallest change users can perceive or that crosses a threshold), decision-based (smallest effect that justifies the cost of adopting the change), or benchmark-based. Power for what matters, not for what you hope to see.
2. **Pilot or prior study, with uncertainty:** published and pilot effects are imprecise and can be inflated by publication or significance-based selection. Use the confidence interval and a justified sensitivity range (for example the interval's lower bound, or a stated uncertainty model) instead of an arbitrary shrinkage coefficient. Never take a point estimate from a pilot with n < ~50.
3. **Convention (Cohen small, medium, large):** last resort, say so explicitly, and prefer "small" unless there is a reason.

**No post-hoc ("observed") power.** Power computed from the effect you just estimated for standard tests largely restates the test statistic and p-value and adds no independent evidence of adequacy. After the fact report the MDE at the achieved n (sensitivity analysis) or the confidence interval of the effect. If asked for observed power, flag the problem instead of producing it.

## Closed-form recipes and effect-size units

`scripts/power.py` routes each test to the right statsmodels solver; pass `test=`.

| Test | `test=` | Effect size | Small / Medium / Large | Notes |
|---|---|---|---|---|
| Two independent means | `t_ind` | Cohen d | 0.2 / 0.5 / 0.8 | `ratio = n2/n1`; returns n per group |
| Paired or one-sample mean | `t_paired`, `t_one` | dz | 0.2 / 0.5 / 0.8 | `dz = d_raw / sqrt(2(1-rho))`; higher within-pair rho means smaller n |
| One-way ANOVA | `anova` | Cohen f | 0.1 / 0.25 / 0.4 | `k_groups=`; returns TOTAL n |
| Two proportions | `two_proportions` | Cohen h from `prop1`, `prop2` | 0.2 / 0.5 / 0.8 | rare events or small n: simulate the exact test |
| One proportion | `one_proportion` | h from `prop1`, `prop0` | 0.2 / 0.5 / 0.8 | reference group treated as infinite |
| Correlation | `correlation` | Pearson r | 0.1 / 0.3 / 0.5 | `n = ((z_a/2 + z_b) / atanh r)^2 + 3` |
| Chi-square | `chi2` | Cohen w, `dof=` | 0.1 / 0.3 / 0.5 | goodness of fit dof = k-1; table dof = (r-1)(c-1) |
| Regression increment | `linear_regression` | f2 | 0.02 / 0.15 / 0.35 | `df_num` tested predictors, `k_total` all predictors; noncentral F with lambda = f2 * n |

```python
from power import sample_size, power, mde, power_curve
sample_size(test="t_ind", effect_size=0.5, power=0.80, alpha=0.05)      # n per group
sample_size(test="t_ind", effect_size=0.5, power=0.80, ratio=3.0)       # 3:1 allocation
mde(test="t_ind", nobs1=30, power=0.80)                                 # smallest d at n=30/group
sample_size(test="two_proportions", prop1=0.40, prop2=0.55, power=0.80)
sample_size("linear_regression", effect_size=0.15, df_num=3, k_total=3, power=0.80)
power_curve(test="t_ind", effect_size=0.5, n_range=range(10, 120, 5), save="power_curve.png")
```

Conversions (a factor-of-2 mistake between d and f quarters or quadruples n):

```
r = d / sqrt(d^2 + 4)              d = 2r / sqrt(1 - r^2)         (equal groups)
f = d / 2   (two groups)           f = sqrt(eta2 / (1 - eta2))    eta2 = f^2 / (1 + f^2)
f2 = R2 / (1 - R2)                 f2 = dR2 / (1 - R2_full)       (added predictors)
h = 2 asin(sqrt p1) - 2 asin(sqrt p2)    w = sqrt(chi2 / N)       beta = log(OR)
```

Work in raw units when the raw difference and SD are known; standardize at the end.

## Simulation when there is no formula

Closed form exists for a handful of tests. For logistic or Poisson regression, mixed and repeated-measures models, cluster-randomized trials, survival, mediation, interactions and custom analyses, simulate. This is the correct method for complex designs, not an approximation: the planning model equals the analysis model.

1. Simulate a dataset of size n from the assumed truth (effect, baseline rate, residual SD, cluster effects, dropout).
2. Analyze it with the exact test or model planned for the real data.
3. Repeat at least 1,000 times (5,000 to 10,000 near the 80 percent decision). Power is the fraction of significant replicates.

```python
from simulate_power import simulate_power, find_sample_size
def gen_and_test(n, rng):
    ...                       # build data under the assumed effect, fit the planned model
    return pvalue < 0.05
print(simulate_power(gen_and_test, n=200, n_sims=2000))                 # power with Wilson CI
n, est = find_sample_size(gen_and_test, target_power=0.80, n_sims=2000)
```

`simulate_power.py` ships four adaptable generators: two-group difference (sanity check against the closed-form t-test), logistic regression, cluster-randomized trial with ICC, repeated-measures linear mixed model.

Correctness points:
- Analyze exactly as planned: covariates, robust SEs and corrections go inside `gen_and_test`.
- Count convergence failures and perfect separation as not significant; frequent failures are themselves a warning about the design.
- Simulate under the null (effect = 0) and confirm the rejection rate is about alpha. If inflated, the planned analysis is anticonservative and the power number is meaningless.
- Seed it, and report the Monte Carlo interval: with 1,000 runs the width near 0.8 is about +/- 0.025, so 0.81 versus 0.79 is noise.
- Clustering: split variance as ICC = tau2 / (tau2 + sigma2) and add a cluster effect to every member. Repeated measures: subject random intercept (and slope if relevant).
- Dropout: simulate missingness directly under the assumed mechanism, or inflate the enrolled n.
- Unequal allocation and strata: generate the exact group sizes the design will produce.

## Adjustments people forget

- **Multiple comparisons:** power each test at the corrected alpha (alpha/m for Bonferroni), or power the whole procedure by simulation. Otherwise every secondary endpoint is underpowered.
- **Dropout and unusable samples:** `n_enroll = ceil(n_analyzed / (1 - dropout))`. 20 percent dropout means enrolling 25 percent more.
- **Clustering:** `DEFF = 1 + (m - 1) * ICC` (m = cluster size). For cluster-randomized designs prefer simulation; the number of clusters matters far more than cluster size.
- **One versus two-sided:** two-sided by default; justify any one-sided test.
- **Unequal allocation:** equal groups are most efficient; pass `ratio=` when allocation is fixed.
- **Only the primary endpoint powered:** interaction tests need much larger n than main effects.
- **A formula for a model you will not fit:** match the power method to the planned analysis.

## Sensitivity analysis and reporting template

Report required n across a plausible range of effects (a power curve or a small table), not one number; this is the real deliverable. For web or product experiments also give run length: `days = n per variant / (daily eligible traffic / variants)`; round up to whole weeks when there is a weekly cycle.

```
A priori power analysis for [primary endpoint]. Smallest effect of interest: [d = 0.50,
reason]. alpha = .05 (two-sided), power = .80, [test], [software and version].
Required n = 64 per group (128 total). Allowing 20% attrition we enrol 160.
Sensitivity: n ranges 45 to 105 per group for d = 0.40 to 0.60 (Figure X).
```

For simulation add the data-generating assumptions (baseline rate, residual SD, ICC, cluster sizes), number of simulations and the Monte Carlo interval. Lock the stopping rule (fixed n or a sequential plan, see sequential-adaptive.md) before launch.

## Scripts

- `scripts/power.py`: `sample_size`, `power`, `mde`, `power_curve` (statsmodels, scipy, numpy, matplotlib).
- `scripts/simulate_power.py`: Monte Carlo harness and worked generators (statsmodels; lifelines optional).
- `scripts/sample_size_fallback.py`: standard-library calculator for two proportions or two means, trade-off table and run length.
