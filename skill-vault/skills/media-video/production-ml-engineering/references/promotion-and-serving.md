# Promotion gates, reproducibility, serving

## Reproducible naming
```python
import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TrainingConfig:
    dataset_uri: str
    model_dir: Path
    seed: int
    learning_rate: float
    batch_size: int


def artifact_name(config: TrainingConfig, code_sha: str) -> str:
    key = f"{config.dataset_uri}:{config.seed}:{config.learning_rate}:{config.batch_size}"
    return f"{code_sha[:12]}-{hashlib.sha256(key.encode()).hexdigest()[:12]}"
```
Record dataset version, code SHA, config hash, metrics and artifact URI with every run.

## Fail-closed promotion gates
Declare gates before training finishes. A missing metric is a failure.
```python
PROMOTION_GATES = {
    "auc": ("min", 0.82),
    "calibration_error": ("max", 0.04),
    "p95_latency_ms": ("max", 80),
}


def assert_promotion_ready(metrics: dict[str, float]) -> None:
    missing = sorted(n for n in PROMOTION_GATES if n not in metrics)
    if missing:
        raise ValueError(f"missing gate metrics: {missing}")
    failures = {
        n: metrics[n]
        for n, (direction, limit) in PROMOTION_GATES.items()
        if (direction == "min" and metrics[n] < limit)
        or (direction == "max" and metrics[n] > limit)
    }
    if failures:
        raise ValueError(f"failed promotion gates: {failures}")
```
Thresholds above are placeholders; set them from the mistake budget.

## Gate content
- Baseline and current production model comparison.
- Primary metric tied to product behavior; guardrails for latency, calibration, fairness slices, cost, error concentration.
- Slice metrics for key cohorts (geography, device, language, source).
- Confidence intervals or repeated-run variance when metrics are noisy; a gain inside the noise is not a gain.
- Human review of failure examples for high-impact models.
- Explicit do-not-ship thresholds.
Offline metrics gate, they do not guarantee. If the model changes product behavior, add shadow evaluation, canary or A/B before full rollout.

## Serving contract
- Artifact: version, training data reference, config, preprocessing, dependency constraints, safe loading (no untrusted pickle; use weights-only or a safe format).
- Input schema rejects invalid, stale or out-of-range features.
- Output schema: prediction, model version, confidence or explanation when useful.
- Timeout, batching, resource limits, fallback; CPU/GPU requirement stated and tested.
- Prediction logs: no PII, enough identifiers for debugging and label joins.
- Tests: missing features, stale features, bad types, empty batches, fallback path, training/serving transform equivalence.
