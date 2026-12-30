---
name: ml-model-evaluation
description: "Use to evaluate an already trained predictive, classification or forecasting model on unseen data against a naive baseline without leakage, compare models, explain with SHAP. Model değerlendirme, çapraz doğrulama, kalibrasyon, tahmin doğruluğu, WMAPE."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# ML model evaluation

Judge a trained model on data it has not seen, against a naive baseline, without leakage; compare candidate models fairly; and explain behaviour with validated SHAP attributions without making causal claims. The principle across model types: a model is worth only what it adds over the free baseline.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

## When to use
- "Is this model any good", held-out metrics, cross-validation, calibration, error analysis by segment.
- Choosing between two or more trained models.
- Forecast accuracy: WMAPE, bias, forecast value added over naive.
- Explaining feature influence of a fitted model (SHAP).

## When not to use
- Designing the experiment or sizing a sample: use experiment-study-design.
- Training or tuning from scratch with no evaluation question; profiling raw data quality: use a data-profiling workflow.
- Deploying, serving or drift monitoring (an operations question).
- Causal questions: attribution and prediction do not identify effects.

## Requirements
- Python 3.10+. `scripts/forecast_backtest.py` and `scripts/paired_compare.py` use the standard library only.
- Metrics and cross-validation: scikit-learn, numpy, pandas, scipy. SHAP module: `shap[plots]` on Python 3.12+ (optional, see references/explanations.md). Time-series extras (statsmodels, aeon) optional.
- A pretrained forecasting model is optional and needs a one-time external weight download; the standard-library backtest needs nothing.
- No paid service is needed.

## Steps
1. **Pin the question.** Model type (classification, regression, forecast, ranking, generative), target, decision the score feeds, which errors cost more, evaluation data and its origin, models and versions. Ask only for what is missing.
2. **Verify the data split before any metric.** Test rows never seen in training or tuning; no duplicates or same entity across the split; no post-outcome or target-derived features; temporal data split by time, grouped data by group. Fit preprocessing inside a Pipeline per fold. Details: [references/metrics-validation.md](references/metrics-validation.md).
3. **Set baselines.** Random, majority or mean, previous model version, and for series naive and seasonal naive. Forecasts: [references/forecasting.md](references/forecasting.md), run `scripts/forecast_backtest.py`.
4. **Score on the held-out set** with the metrics for the type, a confidence interval on the primary metric, per-segment and worst-class results, calibration for probabilities, and latency percentiles when serving matters. Fix the decision threshold from costs before looking at the test set.
5. **Compare models (if more than one).** Identical rows and preprocessing, paired significance (`scripts/paired_compare.py`), winner per subset, practical significance, cost and latency, then a recommendation tied to the priority.
6. **Explain (only when asked or needed).** Follow [references/explanations.md](references/explanations.md): fixed evaluated model, explicit output units and background, additivity check, one output selected, non-causal statement.
7. **Report.** Metrics table with intervals and baselines, segment table, comparison and recommendation, explanation summary, methodology (split, seeds, versions, artifact hash) and limitations.

## Verification
- Show the split evidence (counts, overlap check, time or group boundary) and the baseline numbers next to the model's.
- Every headline metric has an interval or a stated reason it cannot.
- Forecasts: WMAPE recomputed from the raw backtest rows matches the table (`forecast_backtest.py --raw-out` does this); FVA is stated per segment.
- Comparisons: a paired test result, not only two point estimates.
- SHAP: the `assert_allclose` additivity check passed against the exact explained output; shapes and units printed.
- Re-run with the recorded seed reproduces the numbers.
- Anything not run (missing dependency, no GPU) is reported as not verified.

## Pitfalls
- Scoring on training data, or on a test set that influenced tuning or threshold choice.
- Preprocessing fitted before the split; random k-fold on temporal or grouped data.
- Accuracy on imbalanced classes; reporting only averages; one blended number across very different segments.
- Quoting precision from a balanced test set for a rare event: recompute PPV at the assumed field event rate and state it (references/metrics-validation.md, base rate trap).
- MAPE with zero actuals (undefined, drops rows silently); a single train/test split for a forecast.
- Hindsight leakage: forecasts created after the actuals they claim to predict.
- Treating SHAP importance as causal, as a fairness test, or silencing additivity failures.
- Assuming class index 1 is the event of interest; resolve the label through `model.classes_` and state it. A bare SHAP background frame is cut to 100 rows by the default masker; record `len(explainer.data)`.
- Using the TimesFM 3.0 weights in a commercial or production setting (non-commercial license) or loading a checkpoint without a pinned revision.
- Calling a model better because 0.81 beats 0.79 without a paired test or interval.
- Loading untrusted pickle or joblib artifacts for evaluation.

## References
- [references/metrics-validation.md](references/metrics-validation.md): leakage rules, CV choice, metric table, comparison protocol, improvement loop.
- [references/forecasting.md](references/forecasting.md): demand profiling, rolling-origin backtest, WMAPE, bias, FVA.
- [references/explanations.md](references/explanations.md): SHAP workflow and troubleshooting.
- `scripts/forecast_backtest.py`, `scripts/paired_compare.py`, `scripts/shap_tabular_report.py`.
