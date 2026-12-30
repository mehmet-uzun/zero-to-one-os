# Experiment validity and quasi-experimental estimates

## Sample ratio mismatch (SRM) comes first
Before reading any experiment result, compare observed arm counts to the designed split with a chi-square goodness-of-fit test and a strict threshold (alpha = 0.001). A flagged mismatch means assignment or logging is broken: do not interpret the results until the cause is found. Do not use a loose "within 1%" rule; the test depends on sample size.
`python3 scripts/quick_stats.py srm --counts "5012,4890" --split "0.5,0.5"`

## Difference-in-differences (DiD)
Use when a treated and a comparison group are both observed before and after an intervention, not randomized.
1. Check parallel trends in the pre-period first (plot, and an event-study or placebo test with pre-period leads). Without it the estimate is not credible.
2. Estimate the average effect on the treated (ATT) as the treatment-by-post interaction with heteroscedasticity-robust errors:
```python
import statsmodels.formula.api as smf
res = smf.ols("y ~ treated * post", data=df).fit(cov_type="HC3")
att, ci = res.params["treated:post"], res.conf_int().loc["treated:post"].tolist()
```
3. Panel data (repeated units): cluster standard errors by unit (`cov_type="cluster", cov_kwds={"groups": df["unit"]}`) instead of HC3; with few clusters treat intervals as optimistic.
4. If groups differ at baseline, consider matching or reweighting, and report the covariate balance.
5. Report ATT with interval, the pre-trend check, and what the comparison group assumption is.
