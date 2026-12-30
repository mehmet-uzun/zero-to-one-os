# Time-series and dependent-data pitfalls

- Multi-lag autocorrelation tests are a test family. A Ljung-Box flag taken as "any p below 0.05 across 10 lags" fires on pure white noise about 13% of the time (about 2% at one lag). Inspect the p-value lag by lag before concluding.
- Predictive (Granger) causality is not structural causation: past x improves the forecast of y, and a shared driver can produce this. Testing several lags is several hypotheses.
- Unit roots: regress levels only after checking stationarity (ADF plus KPSS); difference or use cointegration for non-stationary series. Cointegration of two already stationary series is meaningless.
- Pair series on a shared index. Series on different calendars or indexes are never zipped by position: reindex or inner-join first, and report how many points were dropped.
- Use autocorrelation-robust (HAC, Newey-West) standard errors when residuals are autocorrelated or heteroscedastic; heavy-tailed data (returns, latencies, revenue) violate normality, so avoid normality-based tests.
- Seed every bootstrap that feeds a report and state the seed; a different seed gives a different interval. For dependent data use a block bootstrap.
- A bootstrap interval centred on the realized statistic measures sampling error of this sample; it does not show that an effect persists out of sample. Validate out of sample.
- Effective sample size is the number of independent observations (years, not days of a daily-aggregated annual series).
- Many strategies, factors or features tested: control FDR (Benjamini-Hochberg) or FWER, and predefine the test plan; do not adjust until p is below 0.05.
