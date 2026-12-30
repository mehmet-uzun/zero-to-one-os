# Bayesian workflow (PyMC + ArviZ)

Never sample first and check later. Eight steps, in order. Requires `pymc` and `arviz` (optional; see SKILL.md). Check installed versions: ArviZ 1.x defaults to 89% intervals (use `ci_prob=0.95` to report 95%), renamed `hdi_prob` to `ci_prob`/`prob`, and replaced `plot_posterior` with `plot_dist`; PyMC major versions change sampler kwargs.

1. Prepare data: standardize continuous predictors (and center outcomes where sensible); handle missing data explicitly; use named `coords`/`dims`.
2. Build the model: weakly informative priors (never flat by default), scale priors to the data and state them in the report; use `pm.Data` for values you will swap for prediction.
3. Prior predictive check: `pm.sample_prior_predictive`. If priors imply implausible data, change them before fitting.
4. Fit with an explicit seed: `pm.sample(draws=2000, tune=1000, chains=4, target_accept=0.9, random_seed=42, idata_kwargs={"log_likelihood": True})`.
5. Diagnostics before any interpretation: R-hat below 1.01, bulk and tail ESS above 400, zero divergences, healthy trace/rank plots (`scripts/bayes/model_diagnostics.py`: `check_diagnostics`, `create_diagnostic_report`).
6. Posterior predictive check: does the fitted model reproduce the observed data? Systematic deviations mean misspecification.
7. Report: posterior summaries with explicit interval width, probability statements (for example P(difference > 0)), ROPE share where a practical-equivalence region is defined, prior sensitivity.
8. Predict on new data via `pm.set_data` and posterior predictive sampling.

## Divergences
Divergences invalidate the fit. Do not just raise `target_accept` and move on: reparameterize first (non-centered form for hierarchical models: `offset ~ Normal(0, 1)`, `theta = mu + sigma * offset`), tighten unrealistic priors, check misspecification. Raising `target_accept` (0.95 to 0.99) is a last step and must still end at zero divergences. Low ESS: more draws, reparameterize, QR decomposition for correlated predictors. High R-hat: longer chains, look for multimodality.

## Priors and likelihoods
| Need | Choice |
|---|---|
| scale parameter | `HalfNormal(1)` or `Exponential(1)` (on standardized data) |
| unbounded coefficient | `Normal(0, 1)` on standardized data; `StudentT(3, 0, 1)` for robustness |
| positive parameter | `LogNormal` or `Gamma(2, 1)` |
| probability | `Beta(2, 2)`; `Uniform(0, 1)` sparingly |
| covariance | `LKJCholeskyCov(eta=2)` |
| continuous outcome | `Normal`; `StudentT` when outliers |
| counts | `Poisson` if equidispersed, `NegativeBinomial` if overdispersed, zero-inflated or hurdle for excess zeros |
| binary | `Bernoulli(logit_p=...)` |

Templates: `assets/linear_regression_template.py`, `assets/hierarchical_model_template.py` (hierarchical templates use non-centered parameterization).

## Model comparison
Fit candidates with `log_likelihood` stored; compare with LOO (`scripts/bayes/model_comparison.py`: `compare_models`, `check_loo_reliability`). On the ELPD scale higher is better and the best model has `elpd_diff` 0. A difference under about 4 means models are similar (prefer the simpler); a larger difference beyond 2 standard errors is strong evidence. Pareto k above 0.7 makes LOO unreliable: use k-fold CV. Bayes factors depend strongly on priors; prefer LOO or posterior-based summaries, and report prior sensitivity. One-sided Bayes factors are no longer provided by Pingouin: compute the posterior probability of the directional hypothesis in PyMC.

## Reporting
State priors, sampler settings, seed, number of chains and draws, R-hat and ESS ranges, divergence count, posterior predictive check result, and interval type (equal-tailed or HDI) with width.
