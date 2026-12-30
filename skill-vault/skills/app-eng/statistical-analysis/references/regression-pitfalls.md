# Regression and model-choice pitfalls

## Purpose first
Inference (standard errors, intervals, tests) points to statsmodels-style models; pure prediction points to a machine-learning workflow with out-of-sample validation. State which one the analysis is, since it changes model, diagnostics and reporting.

## Choose the model by outcome
| Outcome | Independent rows | Repeated or clustered rows |
|---|---|---|
| continuous | OLS (robust SE if heteroscedastic) | linear mixed model or GEE |
| binary | logistic (Firth when rare events or separation) | GLMM or GEE |
| ordinal | proportional-odds logit | mixed ordinal |
| nominal, 3+ levels | multinomial logit | mixed multinomial |
| counts | Poisson, negative binomial if overdispersed, zero-inflated or hurdle if excess zeros | mixed count model |
| time to event | Kaplan-Meier, log-rank, Cox (check proportional hazards) | frailty or stratified Cox |

## Fifteen pitfalls
1. Forgetting the constant term (`sm.add_constant`) unless an intercept is intentionally excluded.
2. Ignoring residual diagnostics (heteroscedasticity, autocorrelation, normality of residuals, leverage).
3. Wrong model for the outcome type (OLS on binary or count outcomes).
4. Ignoring convergence warnings.
5. Misreading coefficients under a link (exponentiate for log and logit links; odds ratios overstate relative risk when the outcome is common).
6. Poisson with overdispersion: check dispersion, move to negative binomial.
7. No robust or clustered standard errors when heteroscedasticity or clustering is present (HC3 default for independent rows, HAC for time series).
8. Too many parameters for the sample (roughly 10-15 observations per predictor; 10-20 events per predictor for logistic).
9. Leakage: fitting on test data or using future information.
10. No out-of-sample validation when prediction is the goal.
11. Likelihood-ratio tests on non-nested models: use AIC/BIC instead; LR tests need nesting.
12. Ignoring influential observations (Cook's distance above 4/n, leverage, studentized residuals beyond 3). For Logit/GLM use `get_influence()`, not `OLSInfluence`.
13. Multiple testing across many coefficients or models without correction.
14. Fitting ARIMA to a non-stationary series without differencing.
15. Confusing prediction intervals with confidence intervals (prediction intervals are wider).

## Confounding and effect checks
- Compare crude and adjusted estimates; a change above 10% after adding a covariate signals confounding by it.
- Multi-feature data (genes, SKUs, sensors): test per feature, then correct and summarize; do not pool features into one aggregate before testing. A sanity check: an aggregated F or t that is wildly larger than the context suggests means the aggregation unit is wrong.
- Report effect size, interval and model fit (adjusted R-squared, AIC/BIC, concordance) with exact p-values.

## Evidence grading for the write-up
| Grade | Criteria |
|---|---|
| strong | small p, effect meaningful in context, narrow interval, assumptions met, robust to sensitivity checks |
| moderate | p below alpha, reasonable effect, minor assumption concerns |
| weak | p below alpha but wide interval, small effect, or assumption violations |
| insufficient | not significant, or convergence or diagnostics failed |
Grade the evidence, never the p-value alone.
