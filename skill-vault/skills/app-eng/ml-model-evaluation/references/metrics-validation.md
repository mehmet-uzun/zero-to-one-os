# Metrics, validation and comparison

## Leakage-free setup
- Fit every preprocessing step (imputing, scaling, encoding, feature selection, target encoding) inside a `Pipeline` or `ColumnTransformer` so it is refit on each training fold. Scaling or imputing before the split leaks test information.

```python
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
pre = ColumnTransformer([
    ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), numeric_cols),
    ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")),
                      ("oh", OneHotEncoder(handle_unknown="ignore"))]), categorical_cols)])
model = Pipeline([("pre", pre), ("clf", estimator)])
```

- Match the split to the data structure: stratified k-fold for imbalanced classes, group k-fold when rows share an entity (user, patient, device), time-series split or rolling origin when order matters. Random k-fold on temporal or grouped data inflates scores.
- Keep a final test set untouched by tuning; report the primary metric on it with a confidence interval (bootstrap or resampled variance).
- Check train/test overlap (duplicate rows, same entity on both sides), target-derived or post-outcome features, and identifier columns. Check training data for personal data that should not be there.
- Set and record seeds; a documented re-run must reproduce the numbers.
- Record provenance of the evaluated artifact: model file hash or version, training data version, library versions. Evaluate only artifacts you trust; do not load unknown pickle files.

## Baselines (always)
Random, majority class (or the mean/median for regression), the previous model version, and for time series naive and seasonal naive. A model that does not beat the baseline on held-out data has no value yet. Overfitting flag: on a 0 to 1 scale metric, a train minus test gap above 0.05 deserves a look (heuristic, not a decision rule).

## Metrics by model type

| Type | Report |
|---|---|
| Classification | accuracy only with balanced classes; precision, recall, F1, AUC-ROC, AUC-PR for imbalance; confusion matrix; micro and macro averages for multiclass; worst-performing classes |
| Calibration | reliability curve, expected calibration error, Brier score; recalibrate (Platt or isotonic) on data separate from the test set |
| Regression | MAE, RMSE, R-squared, residual plots by segment; MAPE only with zero-handling stated |
| Forecasting | WMAPE, bias, FVA over rolling-origin backtest (forecasting.md) |
| Ranking and retrieval | metric at the cutoff users see (NDCG@k, recall@k) |
| NLP and generative | task metrics (exact match, ROUGE, BLEU, perplexity) plus sampled human review |
| Cost to serve | latency percentiles p50, p95, p99 (not averages), throughput, memory, model size |

Choose the threshold from the cost of errors, not 0.5, and write it down before looking at the test set. Report per-segment results; a good aggregate can hide a failing segment.

### Base rate (prevalence) trap
For event detection and alerting, precision read off a balanced or enriched test set does not hold in the field, where the true event rate p is usually far lower. Recall (sensitivity) and specificity belong to the model; precision (PPV) and NPV depend on p:
- PPV = sens*p / (sens*p + (1-spec)*(1-p)); NPV = spec*(1-p) / (spec*(1-p) + (1-sens)*p).
- LR+ = sens/(1-spec) and LR- = (1-sens)/spec do not depend on p; report them with sensitivity and specificity as the prevalence-free summary.
- Example: sens = spec = 0.95 gives PPV 0.95 on a 50/50 test set, but at p = 1% PPV = 0.0095 / (0.0095 + 0.0495) = 0.16 (NPV 0.9995). Per 10,000 cases: 95 true alerts, 495 false ones, so roughly 5 of 6 alerts are false.
- Pick the threshold from the estimated field p and the cost of each error type, and write the assumed p (and its source) in the report next to any PPV or NPV.

## Fairness (only when the output affects people)
Compute metrics per protected group (error rates, selection rate, calibration) with thresholds written before testing; SHAP is not a fairness test.

## Comparing models
1. Same data, same split, same preprocessing, same metric for all candidates.
2. Side-by-side table with all metrics plus cost and latency.
3. Paired significance on identical rows: McNemar (exact) for classifiers, paired bootstrap or paired t-test for continuous errors (`scripts/paired_compare.py`). Do not rely on point estimates.
4. Winner per subset (segment, class, time slice), and practical significance: is the gain worth the cost and the deployment constraint (size, latency)?
5. Robustness on noisy inputs and edge cases that separate the models.
6. Recommendation tied to the stated priority (accuracy, speed, cost) with the methodology written down for reproduction.

## Model improvement loop (when asked to improve, not only evaluate)
Fix the metric, validation set and compute budget first. One change per experiment, same seeds, run the same evaluation, keep the change only if the metric improves, otherwise revert cleanly. Log each attempt: what changed, the metric, the diff. Start broad (different model families) before fine-tuning one, and report the full list of attempts against the starting baseline. Many tries on one validation set overfit it; confirm the final candidate once on the untouched test set.
