# DQS, missingness mechanisms and outlier methods

## Data Quality Score (`scripts/dq_score.py`)

| Dimension | Weight | Computed as |
|---|---|---|
| Completeness | 30 | 1 minus (declared missing + silent-null candidate cells) / all cells |
| Consistency | 25 | Mean over columns of the dominant-type share among present values |
| Validity | 20 | 1 minus invalid / checked; checks: 3*IQR fences on numeric columns (20+ values), `--range col=min:max` rules, dates after `--as-of` |
| Uniqueness | 15 | 1 minus duplicate-row share; with `--key`, the lower of row and key uniqueness |
| Timeliness | 10 | 100 when lag (as-of minus newest timestamp) is within `--max-lag-days`, decaying linearly to 0 at 4x the allowance |

Timeliness is scored only with `--time-column` and `--as-of`; otherwise weights renormalize and the report says so. No dimension is given a placeholder value.

Bands: 85-100 production-ready; 65-84 usable with documented caveats; 0-64 remediation required before use.

## Missingness mechanisms (Rubin)
- MCAR: missingness independent of observed and unobserved data (random sensor drop). Simple imputation is low-bias.
- MAR: depends on observed data (older users skip a field). Impute with a model using the related observed variables.
- MNAR: depends on the missing value itself (high earners skip income). Imputation biases results; escalate to the domain owner.

Screens in `dq_score.py` (heuristic, never proof):
- Co-null: Jaccard overlap of null rows above 0.5 with another column suggests MAR or a shared upstream cause.
- Positional block: a tenth of rows with 3x the overall null rate (and at least 20%) suggests a time or ingestion-order effect, a MNAR-style systematic gap.
- Segment dependence: null rate differs by at least 5 points and 2x across levels (30+ rows each) of a low-cardinality column suggests MAR.
- Nothing found: report "no structure found by these screens", never "MCAR confirmed".

## Action by missing share
| Missing | Action |
|---|---|
| under 1% | Keep rows or drop if data is large; note it |
| 1-10% | Impute only after mechanism is confirmed; add `<col>_was_null` |
| 10-30% | Root cause first; document assumption; indicator column |
| over 30% | Domain review; no blind imputation; consider dropping the column |

Imputation choices: mean (MCAR, symmetric), median (skewed), mode (categorical), forward-fill (slowly changing time series), model-based (MAR, high-value columns), indicator column (preserves the fact of missingness). Keep missing, structural absence, not detected, below limit of quantification and true zero distinct.

## Outlier methods
- IQR fences: x below Q1 - 1.5 IQR or above Q3 + 1.5 IQR (3 IQR for "far out"). Default for business data; weak on heavy skew.
- Z-score above 3: only for roughly normal data with under 5% contamination; mean and SD are themselves distorted by outliers.
- Modified Z (Iglewicz-Hoaglin): 0.6745 |x - median| / MAD above 3.5. Preferred for skewed data; MAD of 0 on discrete columns makes it unusable.
- Classify each flag: likely error (physically impossible: correct or drop after approval), legitimate extreme (keep, document, consider log scale for modeling), unknown (flag, do not remove). Show how much the mean, SD and any downstream result move with and without the flagged values.

## Silent failures that raise no error
Sentinels (`0`, `-1`, `9999`) meaning unknown; timezone-naive timestamps; trailing whitespace breaking joins; encoding mix-ups (mojibake); numbers stored as text or in scientific notation; new categories added upstream and silently dropped; free text masquerading as categorical (cardinality explosion).

## Split leakage
Hash each row without the split column; the same fingerprint in two splits is leakage (print counts only, never raw rows). Also check shared entities or groups across splits and overlapping time intervals (`missingness_leakage_audit.py`). Keep the test split untouched until the final evaluation. Any hit fails the audit.

## Monitoring setup
Pick 5-8 critical columns; set maximum null percent (about 1.5x the observed rate, at least 1%), value bounds (3 IQR fences), allowed domain, freshness lag; compare against a known-good baseline with a 2-SD mean-shift check (`--baseline`); schedule at ingestion cadence. `--monitor` prints starting thresholds.
