# ML production code overlay

Load in addition to the language file (usually `python.md`) when the diff touches data extraction, labels, features, training, evaluation, model packaging, inference, monitoring or model promotion. Reviews the step from "works in a notebook" to a production-safe ML system. Python style, unsafe deserialization and SQL performance stay with `python.md`, the security lens and the database reviewer.

## Before reviewing

- Identify which stages the diff touches: data, labels, features, training, evaluation, packaging, serving, monitoring, deployment.
- Look for a design note stating the decision the model serves, the cost of each error type, the metric goals and the assumptions. Missing framing on a new model is itself a finding.
- Run what exists (unit tests, project eval commands). Do not install packages without approval. Useful greps:

```bash
git grep -nE "train_test_split|random_split|fit_transform|predict_proba|model_version|feature_store|artifact"
git grep -nE "customer_id|email|phone|api_key|secret|token" -- '*.py' '*.sql' '*.ipynb'
```

- Notebooks: inspect executed outputs and hidden state; a notebook required for production retraining is a finding unless the repo has a deliberate notebook-to-pipeline workflow.

## Blockers

- Random train/test split on time-dependent or user-dependent data.
- Features built from fields not available at prediction time (future labels, post-outcome fields, mutable aggregates).
- Offline metric improves while important slices regress.
- Training preprocessing copied by hand into serving code.
- Model version missing from prediction logs.
- Promotion that depends on a notebook, a manual chart or a local file.
- Monitoring that checks only uptime, not data or prediction quality.
- Rollback that requires retraining.
- Secrets, credentials or personal data in datasets, notebooks, logs, prompts or artifacts.

## Data contract and leakage

- Entity grain, primary key, label timestamp, feature timestamp and dataset snapshot or version are explicit.
- Splits respect time, entity grouping and production prediction boundaries.
- Feature joins are point-in-time correct.
- Missing values, units, ranges, categorical domains and schema drift are validated before training and before serving.
- Sensitive attributes excluded or justified, with retention and logging controls.

## Training reproducibility

- Runnable from code, config, dataset version and seed, without notebook state.
- Hyperparameters, preprocessing, dependency versions, code commit, metrics and artifact location recorded.
- Randomness and GPU nondeterminism handled deliberately.
- Transformations do not mutate shared data frames or global config.
- Retries idempotent; a known-good artifact can never be overwritten without versioning.

## Evaluation and promotion

- Metrics compared against a baseline and the current production model.
- Promotion gates declared before model selection, and they fail closed.
- Metrics chosen for the error costs of the decision (precision, recall, calibration, latency, cost), not generic accuracy; thresholds treated as explicit product decisions, not magic constants.
- Slice metrics for important cohorts, sources, regions, devices, languages and sparse segments.
- False positives and false negatives inspected and grouped; recurring mistakes become eval slices or regression tests.
- The test set is not tuned against repeatedly.

## Serving and deployment

- Training and serving transformations shared, or tested for equivalence.
- Input schema rejects stale, missing, invalid and out-of-range features.
- Output carries the model version, and confidence or calibration where useful.
- Inference has timeouts, resource limits, defined batching and a fallback.
- The artifact packages preprocessing, config, version, dataset reference and dependency constraints.
- Rollout supports shadow, canary, A/B or immediate rollback as the risk requires.

## Monitoring

- Service health, feature drift, prediction drift, label arrival, delayed quality and business guardrails.
- Logs carry enough identifiers to join predictions to delayed labels without leaking sensitive data.
- Alerts have thresholds and owners; rollback names the previous artifact, config, data dependency and traffic switch.

## Output addition

End with:

```
Decision: APPROVE | APPROVE WITH WARNINGS | BLOCK
Primary risks: data leakage | irreproducible training | weak evaluation | unsafe serving | missing monitoring | other
Tests run: <commands and results>
```

Block on any plausible leakage, irreproducible promotion, unsafe serving behavior, missing rollback for a production deployment, sensitive data exposure, or a critical evaluation gap.
