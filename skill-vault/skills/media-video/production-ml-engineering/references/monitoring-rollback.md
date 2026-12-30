# Monitoring, rollback, tracking

## Signals
- System: availability, error and timeout rate, queue depth, p50/p95/p99 latency, cost per prediction.
- Data: feature null rate, range drift, categorical drift, freshness drift.
- Model: prediction and confidence distribution drift, per-version dashboards for canaries.
- Quality: label arrival health, delayed quality metrics, business KPI guardrails.
- Re-evaluation triggers: metric drop of about 5 percent on the golden set, upstream model or data source change, input distribution shift.

## Rollback plan (name each)
Previous artifact, config, data dependency, traffic-switch mechanism, trigger condition, owner. Rollback must be a switch to a known-good artifact, never a retrain.

## Runbook and refresh
Alert owners, drift checks, retrain criteria, runbook updates after each incident, regression added for each production bug (missing feature, stale label, bad artifact, schema drift, serving mismatch).

## Experiment tracking (optional, open source)
MLflow is a framework-agnostic option; any tracker that records the same fields works.
```python
import mlflow
mlflow.set_experiment("churn-baseline")
with mlflow.start_run(run_name="gbm-v1"):
    mlflow.log_params({"lr": 0.05, "seed": 7})
    mlflow.set_tags({"code_sha": "<sha>", "dataset": "<snapshot-id>"})
    mlflow.log_metric("auc", 0.84)
    mlflow.log_dict(config, "config.json")
```
- Run `mlflow ui` locally (default port 5000).
- Register a model version only after the promotion gates pass; mark the serving version with an alias (for example `champion`) so rollback means moving the alias. Newer MLflow versions deprecate fixed stages in favor of aliases; check the installed version's docs.
- Tag every run with code SHA and dataset snapshot for lineage; autologging helps but still add those tags.
