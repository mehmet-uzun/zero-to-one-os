# Reading A/B results

Order: (1) SRM check (quasi-experimental.md), (2) the pre-registered primary metric, (3) test, (4) interval and effect size, (5) decision.

## Test by metric
| Metric | Test |
|---|---|
| conversion rate | two-proportion z-test (or Fisher's exact for small counts) |
| mean (revenue per user, latency) | Welch t-test; heavy tails: log transform, trimmed mean, rank test or bootstrap |
| multi-category counts | chi-square (independence or goodness of fit) |
| single sample vs constant | one-sample t-test |
Dependency-free fallback: `python3 scripts/quick_stats.py ztest|ttest|chi2|srm|ci ...` (or use scipy/statsmodels/pingouin when installed).

## Decision table
| Significant at alpha | Effect size and interval | Decision |
|---|---|---|
| yes | meaningful, interval clear of the practical threshold | ship |
| yes | tiny or interval reaches negligible values | hold: significant but not worth the cost |
| yes | harms a guardrail metric | do not ship regardless |
| no, adequately powered | interval excludes effects that matter | stop, no meaningful effect |
| no, underpowered | interval still contains effects that matter | extend or redesign; do not conclude "no effect" |
Ask: if the effect were exactly as measured, would the decision change? Statistical and practical significance are two separate questions.

## Validity threats to raise unprompted
- Peeking and early stopping inflate false positives: use the pre-set stopping rule or a sequential method.
- More than 3 metrics: multiple comparisons (Holm or Benjamini-Hochberg; Bonferroni is conservative).
- Interference (SUTVA): units in different arms influence each other (social features, shared inventory).
- Simpson's paradox: aggregate effect reverses within segments; look at segments, label them exploratory.
- Novelty effect: early lifts decay; re-measure after the novelty period.
- Clustered units (users within regions): independent-row tests understate variance.
- A non-significant result with a wide interval is not evidence of no effect: run a sensitivity analysis (minimum detectable effect), equivalence test or Bayesian estimate. Do not compute observed power after the fact.

## Communication pattern
Result (one sentence with effect, interval, p-value, effect size), what the numbers are, why it matters in business units, what to do (ship, hold, extend, kill).
