# Explaining a fitted model with SHAP

SHAP describes how a fitted model maps inputs to outputs under a masking and background choice. It does not establish causality, fairness, recourse or mechanism, and it is not a substitute for predictive validation.

## Operating rules
1. Explain a fixed, already evaluated model.
2. Explain held-out or clearly labelled rows. Draw the background only from an appropriate training or reference population, without targets, identifiers or leakage columns.
3. State the explained output: regression value, raw margin, probability, log loss, logit. For a classifier, class index 1 is not automatically the event of interest (in the built-in breast-cancer data class 1 is benign, so positive SHAP values raise the benign probability, not cancer risk). Resolve the requested label through `model.classes_`, record its meaning, and print it in the report.
4. Prefer the `shap.Explanation` API: `explainer(X)` (some options such as deep ranked outputs, gradient sampling budgets and Kernel SHAP `nsamples` still need `.shap_values(X)`; keep their output index and baseline explicit). For multi-output models select one output first: `explanation[..., class_index]` (not the pre-0.45 `values[class_index]`).
5. Check `base_values + values.sum(axis=1)` against the exact model output with `assert_allclose`. Never silence an additivity failure until shape, preprocessing, model version, output space and row order are checked.
6. Never deserialize untrusted pickle, joblib or model files; they can execute code.
7. Never average signed attributions across classes.

## Requirements
Python 3.12+ and `shap[plots]` (the script was written against 0.52.0; pin the version you validated), scikit-learn, numpy, pandas, matplotlib. Optional; skip the whole module if installation is not possible and say so.

```bash
python3 -m venv .venv && . .venv/bin/activate
python3 -m pip install "shap[plots]==0.52.0" scikit-learn pandas matplotlib
python3 scripts/shap_tabular_report.py --output-dir shap-report
```

The script uses a built-in dataset and no downloads; treat it as a template and swap in your model while keeping the output selection and additivity assertion. It labels the default output as benign probability, keeps the requested background up to the training-set size via an explicit masker, records `len(explainer.data)`, and rejects non-finite tolerances. Some SHAP 0.52 forest configurations can fail explicit reconstruction; report that failure instead of loosening the tolerance.

## Define the explanation target first
Record model and preprocessing version, exact callable or method explained, output name or index and units, rows, background population, masker and explainer, library versions. Defaults differ by model family (XGBoost binary classification commonly gives log-odds margins, scikit-learn tree classifiers one probability per class); never infer units from a plot.

## Explainer and masker choice

| Situation | Choice | Constraint |
|---|---|---|
| Supported tree ensemble | `TreeExplainer` | `model_output="probability"` or `"log_loss"` needs interventional perturbation and background data |
| Linear model | `LinearExplainer` | masker decides interventional or correlation-aware behaviour |
| Few features | `ExactExplainer` | cost grows exponentially with feature count |
| General tabular callable | `PermutationExplainer` | budget at least one forward and reverse permutation, `max_evals >= 2 * n_features + 1` |
| Grouped features, text, images | `PartitionExplainer` | the partition tree changes the game (Owen values) |
| Differentiable network | `DeepExplainer` or `GradientExplainer` | test operator support, output shape, background |
| Legacy workflow | `KernelExplainer` | usually much slower |

Tree probability explanations:

```python
background = shap.sample(X_train, 100, random_state=7)
explainer = shap.TreeExplainer(model, data=background,
                               feature_perturbation="interventional", model_output="probability")
exp = explainer(X_test)[..., class_index]
np.testing.assert_allclose(exp.base_values + exp.values.sum(axis=1),
                           model.predict_proba(X_test)[:, class_index], rtol=1e-5, atol=1e-6)
```

`approximate=True` goes on the call, not the constructor, and must be labelled approximate.

A bare background frame passed to a default masker is capped at 100 rows. To keep a larger sample, wrap it: `data=shap.maskers.Independent(background, max_samples=len(background))`, then record `len(explainer.data)` so the reported background size is the one actually used.

Output names with `PermutationExplainer` (SHAP 0.52): the generic selector can drop `output_names`, and combining an ellipsis with a string output index fails. Set the names explicitly (`all_outputs.output_names = [str(c) for c in model.classes_]`) and resolve a name to an integer first: `explanation[..., list(explanation.output_names).index("name")]`.

Background: the data defines what a hidden feature means, so it is part of the question (relative to the training population, to recent production traffic, to a control cohort). Do not use the explained row alone, the full dataset by default, or synthetic mean rows that break categorical or physiological constraints. Check convergence by comparing baselines and top attributions at 25, 50, 100, 250 rows across several seeds and record the selection rule. `Independent` masker can create impossible rows for dependent features; `Partition` with `clustering="correlation"` groups correlated features (descriptive, not causal).

## Pipelines
Explain either transformed space (fast, specialised explainers; aggregate one-hot levels only after keeping signed local values, and say whether global importance is the mean absolute value of the group sum or the sum of mean absolute values) or raw space through a callable wrapping the whole pipeline (source-level, slower, may create unrealistic raw combinations).

## Plots by question
Average magnitude: bar. Direction and spread globally: beeswarm. One prediction: waterfall (one row). One feature's behaviour: scatter. Sample patterns: heatmap. Cohort comparison: `bar(exp.cohorts(labels).abs.mean(0))`. Text and images: text and image plots with domain maskers. Document the rule used to pick local rows; do not pick only dramatic ones.

## Troubleshooting order
1. Print Python, shap, model-library, numpy versions.
2. Same transformed columns, order, dtype, missing-value encoding as at fit time.
3. Print `values.shape`, `base_values.shape`, `data.shape`, feature and output names.
4. Confirm output index and units (raw margin versus `predict_proba` is the usual mismatch).
5. Recompute predictions on the same rows in the same order.
6. Try a smaller batch and a representative background.
7. Only then investigate version compatibility or approximation settings. `check_additivity=False` only after quantifying and recording a documented library limitation, never for huge, non-finite or wrong-unit values.

## Stability and reporting
Repeat across model refits or folds, background samples, seeds and budgets. Intervals over background samples describe sampling variation for a fixed model, not total uncertainty. Report: output and units, baseline population, explainer and masker, sample count and selection, output index, additivity error, correlated or grouped features, local versus aggregate versus cohort, and an explicit statement that the result is not causal and not a fairness test (a protected feature with small SHAP magnitude does not rule out proxy discrimination; pair with error-rate and calibration metrics per group).
