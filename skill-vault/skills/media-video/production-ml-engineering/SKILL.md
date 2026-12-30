---
name: production-ml-engineering
description: "Use when building or reviewing a production ML system (classifier, ranking, forecasting): data and prediction contracts, leakage checks, reproducible training, error-analysis loop, serving, monitoring, rollback. Üretim ML, MLOps, model izleme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Production ML engineering

Turn model work into a production system: explicit contracts, repeatable training, fail-closed promotion gates, a testable serving path, monitoring and a rollback. Compress the work into an iteration compact before touching model code.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

## When to use
- Planning or reviewing a production ML feature: model refresh, ranking, recommender, classifier, embedding or forecasting pipeline.
- Converting notebook code into a reusable training, evaluation, batch or online inference pipeline.
- Designing promotion criteria, offline and online evals, experiment tracking, rollback.
- Debugging data drift, label leakage, stale features, artifact mismatch, train/serve skew.
- Adding monitoring, shadow traffic, canary rollout or post-deploy quality checks.

## When not to use
- One-off exploration or a throwaway notebook (see notebook-editing, data-profiling-quality).
- LLM-specific eval harnesses and fine-tuning (use the dedicated LLM eval skills).
- Experiment design and power analysis (see experiment-study-design).

## Scope calibration
Use only the lanes that fit. Do not assume labels, online serving, a feature store, GPUs, human review, A/B tests or real-time feedback. Do not add heavy MLOps machinery when a data contract, a baseline, an eval script and a rollback note make the change reviewable. State assumptions explicitly when labels, delayed outcomes, slice definitions, traffic or monitoring ownership are missing. Treat examples as scaffolds: swap metrics, serving mode, stores and rollout mechanics for project-native ones.

## Steps
1. Fill the Iteration Compact (below) and keep it PR-sized.
2. Define the prediction contract: target, decision owner, input entity, output schema (with model version and confidence), serving mode (batch, online, streaming), fallback when the model or a dependency is down, human override path, privacy and retention rules.
3. Lock the data contract (see `references/data-and-leakage.md`): entity grain and key, label definition and availability delay, feature timestamps and freshness SLA, point-in-time joins, split policy, required columns and ranges, sensitive fields, dataset snapshot ID. Check leakage first.
4. Build a baseline and its scoring path before adding complexity: confusion matrix, calibration notes, latency and cost estimate, known weaknesses, tests for score shape and determinism.
5. Make training reproducible: typed config, pinned dependencies, seeds, dataset version, code SHA, config hash, metrics and artifact URI recorded; preprocessing saved with the model; every step idempotent. Example in `references/promotion-and-serving.md`. For deep learning idioms see `references/dl-training-idioms.md`; for multi-GPU strategy see `references/dl-distributed.md`; templates in `scripts/`.
6. Run the error analysis loop after every baseline, run or threshold change (below).
7. Declare promotion gates before training finishes and make them fail closed (`references/promotion-and-serving.md`).
8. Package for serving: versioned artifact bundle, input validation, timeout, batching, fallback, PII-safe prediction logs with model version, integration tests for missing, stale and bad-typed features and empty batches.
9. Roll out with shadow, canary or A/B; name traffic split, dashboards, guardrails, rollback artifact and rollback trigger.
10. Operate: monitoring, label-arrival health, retrain criteria, runbook (`references/monitoring-rollback.md`). Keep the observation ledger.

## Iteration compact
```text
Goal / who cares / decision owner:
Action the model changes:
Success metric / guardrail metrics:
Mistake budget (unacceptable vs acceptable mistakes):
Assumptions / constraints:
Labels and data snapshot:
Baseline:
Candidate signals:
Threshold or config plan / eval slices:
Known risks:
Next experiment (falsifiable):
Rollback or fallback:
```

## Decision loop (ambiguous or high-impact work)
1. Start from the decision, not the model.
2. Name who pays for false positives, false negatives, latency, compute, opacity.
3. Turn ambiguity into hypotheses: which signal separates outcomes, what would disprove it, which simple baseline is hard to beat.
4. Check prior art before building a bespoke system.
5. Score options as (probability, confidence) x (cost, severity, impact).
6. Consider adversarial behavior, incentives, distribution shift, feedback loops.
7. Prefer the simplest change that reduces the most important mistake.
8. Record decision, evidence, counterargument and the next reversible step.

## Metric and mistake economics
- Pick metrics from failure costs. State which mistake a metric makes cheaper, which more likely, and who absorbs it.
- Precision when a wrong positive dominates cost; recall when a miss dominates; F1 only when the tradeoff is balanced and explainable; AUC or ranking metrics when ordering matters.
- Latency, throughput, memory and cost are first-class metrics.
- Compare with a baseline and the current production model before celebrating an offline gain.
- Treat production feedback as delayed, biased, partially covered labels, not ground truth.
- Noisy metrics: report confidence intervals or repeated-run variance, never a single point.

## Features and hypotheses
- Each feature family needs a theory of separation and a statement of how it could leak the future.
- Noisy labels: adjudication, label confidence, soft targets. Imbalance: compare weighted loss, resampling, threshold movement, calibration. Missing values: informative, imputable or a reason to abstain. Outliers: clip, bucket, investigate or keep as rare signal. Correlated features: redundant, unstable or proxies for unavailable state.
- No added model complexity until error analysis shows the baseline fails for a reason more signal or capacity can fix.

## Error analysis loop
1. Split mistakes: false positives, false negatives, abstentions, low-confidence cases, system failures.
2. Cluster by shared traits: language, entity type, source, time, geography, device, sparsity, feature freshness, label source, model version.
3. Separate model mistakes from data bugs, label ambiguity, product ambiguity, instrumentation gaps, serving mismatch.
4. Map each large cluster to one move: better labels, better features, better threshold or config, better product fallback.
5. Preserve each important mistake as a regression test, eval slice, dashboard panel or runbook entry.
6. Write the next iteration as a falsifiable experiment.
The loop is mistake, cluster, hypothesis, experiment, evidence, simpler system. Not train, metric, ship.

## Observation ledger
```text
Iteration / change / why it mattered:
Metric and slice movement:
False positives / false negatives / unexpected errors:
Decision / tradeoff accepted:
Lesson captured / regression added / debt created:
Next iteration:
```

## Verification
- [ ] Prediction contract explicit and testable; data contract has grain, label timing, feature timing, snapshot.
- [ ] Leakage checked against prediction-time availability.
- [ ] Training reproducible from code, config, data version, seed (rerun and compare metrics).
- [ ] Metrics compared with baseline and current production model; slices and guardrails included.
- [ ] Promotion gates automated and fail closed (a missing metric fails).
- [ ] Training and serving transforms shared or equivalence-tested.
- [ ] Artifact carries version, config, dataset reference, preprocessing; serving has timeout, fallback, rollback.
- [ ] Monitoring covers system health, feature drift, prediction drift, delayed labels.
- [ ] No sensitive data in artifacts, logs, prompts or examples.
Return concrete artifacts (contract, gates, pipeline steps, test plan, rollout plan or review findings) and name the unknowns that block production readiness instead of filling them with assumptions.

## Pitfalls
- Notebook state required to reproduce the model.
- Random split leaking future data; feature joins ignoring event time and label delay.
- Offline metric up while important slices regress.
- Thresholds tuned repeatedly on the test set.
- Preprocessing copied by hand into serving code.
- Model version missing from prediction logs.
- Monitoring only checks uptime.
- Rollback that needs retraining instead of switching to a known-good artifact.

## Requirements
Python. A deep learning framework and GPU only for DL jobs. Experiment tracking is optional and open source (MLflow pattern in `references/monitoring-rollback.md`). No mandatory external service.

## References
- `references/data-and-leakage.md`: data contract and leakage checks.
- `references/promotion-and-serving.md`: reproducibility snippet, fail-closed gates, serving contract, confidence intervals.
- `references/monitoring-rollback.md`: signals, rollback plan, experiment tracking and lineage.
- `references/dl-training-idioms.md`: PyTorch idioms with good/bad pairs.
- `references/dl-distributed.md`: strategy by model size, Lightning structure.
- `scripts/`: runnable Lightning module, data module and trainer templates (`python3 -m py_compile` for syntax; run needs torch and lightning).
