---
name: statistical-analysis
description: "Use on already collected data to pick and run the right test or model: hypothesis tests, regression, assumption checks, effect size, confidence intervals, A/B result reading, Bayesian. Anlamlı mı, t-testi, ANOVA, ki-kare, regresyon, p-değeri, A/B sonucu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Statistical analysis

Choose the right test or model for collected data, verify its assumptions, report effect sizes with uncertainty, read experiment results into a decision, and avoid significance hunting. An analysis a reviewer cannot tear apart: planned test, checked assumptions, honest effect size, complete write-up.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

## When to use
- Compare groups, test a relationship, fit a regression, read an A/B result, size a sample, report results.
- "Is this significant?", t-test, ANOVA, chi-square, correlation, logistic or count models, Bayesian estimation.

## When not to use
- Judging whether the data is clean (data-profiling-quality) or reshaping and joining it (data-wrangling).
- Designing or instrumenting the experiment itself (experiment-design method); machine-learning model building without inference.

## Requirements
- Python 3.10+ with `scipy>=1.11`, `statsmodels>=0.14.6`, `pingouin>=0.6`, `pandas`, `matplotlib`, `seaborn` for the main workflow; `pymc` and `arviz` optional for Bayesian work. No paid service.
- Dependency-free fallback: `scripts/quick_stats.py` (standard library only).
- Library notes: Pingouin 0.6+ column names are `p_val`, `cohen_d`, `CI95`, `p_unc`; `pg.ttest` reports the absolute `cohen_d` (get a signed value with `pg.compute_effsize(a, b, eftype='cohen')`) and its `power` column is observed power, never used to read a null result; `correction='auto'` picks Welch from unequal sample sizes, not variance evidence, so use `correction=True` for a prespecified independent-groups comparison; Pingouin 0.7 fixed mixed and repeated-measures corrections, so do not reproduce an older analysis by only changing the reported version; `statsmodels` with SciPy 1.16+ needs 0.14.6+; ArviZ 1.x reports 89% intervals by default (pass `ci_prob=0.95` to `summary` and `plot_dist`; `az.hdi` takes `prob=`) and replaced `plot_posterior` with `plot_dist`; PyMC 6 returns an xarray DataTree; one-sided Bayes factors were removed from Pingouin, and a PyMC shared-variance normal model is neither Welch's test nor a Bayes factor. Check the installed versions and current docs before relying on any signature.

## Steps
1. Frame the question before touching the data: hypothesis, outcome, predictors, design (independent or paired, number of groups, clustering), alpha, and the planned test. Lock the plan; choosing the test after seeing results is p-hacking. Note which analyses are confirmatory and which are exploratory.
2. Inspect the data: per group n, mean, SD, median, missing values; plot raw data. Unequal groups, missingness, floor or ceiling effects, outliers and dependence change the test; tell the user rather than silently working around them. Understand missingness (MCAR/MAR/MNAR) before dropping rows; use multiple imputation or a model when it is not MCAR and say what was done.
3. Select the test (table below; details in [references/test-selection.md](references/test-selection.md); model choice in [references/regression-pitfalls.md](references/regression-pitfalls.md); time series in [references/time-series-pitfalls.md](references/time-series-pitfalls.md)).
4. Check assumptions and report them ([references/assumptions-and-diagnostics.md](references/assumptions-and-diagnostics.md); `scripts/assumption_checks.py`, run with `python3 -c` after adding `scripts/` to `sys.path`). Independence is a design question, not a test. If an assumption fails, switch to the remedial test and report both the plan and the change.
5. Run the test and compute the effect size and its interval with it. For experiments run the SRM check first ([references/quasi-experimental.md](references/quasi-experimental.md), [references/ab-test-reading.md](references/ab-test-reading.md)).
6. Correct for multiple comparisons when running a family (Tukey for post-hoc ANOVA; Games-Howell when variances differ; Holm or Benjamini-Hochberg otherwise) and name the method. Declare the all-pairs family in the plan instead of conditioning post-hoc tests on a significant omnibus result.
7. Report with [references/report-templates.md](references/report-templates.md): descriptives, test statistic with df and exact p, effect size with interval, assumption checks, every planned analysis (including non-significant ones).
8. Sanity-check the numbers against an independent route (a second library, `scripts/quick_stats.py`, or a manual computation) and state limitations.

## Test selection
| Question | Normal, assumptions hold | Otherwise |
|---|---|---|
| 2 independent groups, continuous | Welch t-test | Mann-Whitney U |
| 2 paired groups | paired t-test | Wilcoxon signed-rank |
| 3+ independent groups | one-way ANOVA (Welch ANOVA if variances differ) | Kruskal-Wallis |
| 3+ repeated measures | repeated-measures ANOVA (check sphericity) | Friedman |
| binary or categorical outcome | chi-square, Fisher's exact when expected counts are below 5 | McNemar for paired |
| two continuous variables | Pearson | Spearman or Kendall |
| continuous outcome, predictors | linear regression | robust SE, GLM, transform |
| binary outcome, predictors | logistic regression | Firth for rare events |
| counts | Poisson, negative binomial if overdispersed | zero-inflated or hurdle |
| time to event | Kaplan-Meier, log-rank, Cox | stratified or frailty |
| clustered or nested data | mixed model or GEE | cluster-robust SE |
Every test has a Bayesian counterpart ([references/bayesian-statistics.md](references/bayesian-statistics.md), workflow in [references/bayesian-workflow.md](references/bayesian-workflow.md)): use it for direct probability statements, evidence for the null, small or sequential data, prior information or hierarchical structure.

## Assumption failures and remedies
- Normality: a non-significant Shapiro-Wilk or Levene result does not verify the assumption, and n = 30 is not a universal robustness threshold (tails, skew, imbalance and dependence matter). Diagnose the right quantity: difference scores for a paired t-test, residuals for regression. Judge plots and the design, and never switch tests automatically on a diagnostic p-value. Rank tests change the question (distribution or rank contrast, not a median test); if the departure is severe, consider a transform, bootstrap or robust model chosen for the estimand. For n of 100 or more weigh the Q-Q plot over the Shapiro-Wilk p-value; use Lilliefors, not plain KS, when parameters are estimated.
- Equal variances: prespecify Welch for independent mean comparisons (`pg.ttest(..., correction=True)`), Welch ANOVA with Games-Howell pairwise tests (`pg.welch_anova`, `pg.pairwise_gameshowell`) for a heteroscedastic multi-group design, HC3 robust SE or WLS for regression (HC3 fixes heteroscedasticity only, not clustering, confounding or a wrong mean model).
- Linearity: polynomial terms, transformations, GAM. Independence violated: mixed model, GEE, time-series methods.
- Outliers: investigate errors first, keep valid points, report results with and without them (sensitivity); never delete to reach significance.

## Effect sizes and power
| Test | Effect size | small / medium / large |
|---|---|---|
| t-test | Cohen's d (Hedges' g for small n) | 0.2 / 0.5 / 0.8 |
| ANOVA | partial eta squared | 0.01 / 0.06 / 0.14 |
| correlation | r | 0.1 / 0.3 / 0.5 |
| regression | R-squared | 0.02 / 0.13 / 0.26 |
| chi-square | Cramer's V | 2x2: 0.10 / 0.30 / 0.50 (df* = 1); df* = 2: 0.07 / 0.21 / 0.35 |
Benchmarks are conventions: interpret in context and lead with the effect size and its interval (for example `pg.compute_esci`). For nonparametric tests report medians and a rank-based effect (rank-biserial).

Power: plan sample size before data collection with the minimum effect of practical interest (`statsmodels.stats.power`: `tt_ind_solve_power`, `FTestAnovaPower`, `NormalIndPower`; `FTestAnovaPower` returns the total N and uses Cohen's f). After the fact use a sensitivity analysis (minimum detectable effect at the achieved n). Do not compute observed or retrospective power: it is a function of the p-value; where sources disagree, this rule wins ([references/effect-sizes-and-power.md](references/effect-sizes-and-power.md)).

## Statistical integrity
1. Separate confirmatory from exploratory analyses; label post hoc findings.
2. No shopping for significance: a non-significant planned test is the result; do not try other tests, subgroups or outlier rules until p drops below alpha.
3. Correct for families of tests and say how.
4. "Not significant" is not "no effect": give the interval, sensitivity analysis, or an equivalence or Bayesian analysis.
5. Significance is not importance: with large n trivial effects reach p below .001.
6. Seeds, library versions and a runnable script for anything simulation-based.
7. Causal language only for randomized or properly identified designs (DiD with a pre-trend check and robust or clustered errors, see quasi-experimental.md); associations stay associations.

## Verification
- The planned test, assumption checks and any switch are written down before and after the run.
- The effect size and its interval are reported with every test statistic; p-values are exact.
- A second route (library cross-check, `quick_stats.py`, or by hand) reproduces the headline numbers.
- Multiple-comparison method named; all planned analyses reported.
- Bayesian runs: R-hat below 1.01, ESS above 400, zero divergences, posterior predictive check done.

## Pitfalls
- Deciding the test after peeking; optional stopping without a sequential method.
- Reading p as the probability the effect is real, or the size of the effect.
- Treating rows as independent when subjects, sites or time create dependence.
- Normality tests on huge samples flagging trivial departures, or tiny samples that cannot detect them.
- Pooling heterogeneous features before testing; Simpson's paradox across segments.
- Post hoc power, Bonferroni-free mass testing, or reporting only the significant outcomes.

## References
- [references/test-selection.md](references/test-selection.md), [references/assumptions-and-diagnostics.md](references/assumptions-and-diagnostics.md), [references/effect-sizes-and-power.md](references/effect-sizes-and-power.md), [references/report-templates.md](references/report-templates.md)
- [references/regression-pitfalls.md](references/regression-pitfalls.md), [references/time-series-pitfalls.md](references/time-series-pitfalls.md)
- [references/ab-test-reading.md](references/ab-test-reading.md), [references/quasi-experimental.md](references/quasi-experimental.md)
- [references/bayesian-statistics.md](references/bayesian-statistics.md), [references/bayesian-workflow.md](references/bayesian-workflow.md)
- Scripts: `scripts/assumption_checks.py`, `scripts/quick_stats.py`, `scripts/bayes/model_diagnostics.py`, `scripts/bayes/model_comparison.py`; templates in `assets/`.
