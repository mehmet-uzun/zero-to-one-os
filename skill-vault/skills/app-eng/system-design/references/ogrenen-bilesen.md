# Adding a learned component to a codebase that has none

Methodology for integrating a machine-learning component (recommendation, classification, forecasting) into a non-ML application, from problem framing to a baseline model. Architecture and integration first, model second.

## Phase 1: problem framing and feasibility

1. Heuristic check: could a simple rule (regex, sorting, threshold) solve it faster? If yes, ship that first and keep it as the permanent fallback and baseline.
2. Metric: name the business metric the model must improve (click-through, latency, review time) and the baseline value.
3. Mistake budget: define what a bad prediction looks like, how often it is tolerable, and how the system behaves when it occurs.

Ask these before proposing any architecture.

## Phase 2: data readiness

1. Audit where training data lives (live database, static file, API) and who owns it.
2. Draft a data contract for approval: required features, types, what happens when a feature is missing.
3. Prevent leakage: split chronologically for time-dependent data; no future information in the training set.

## Phase 3: architectural integration and decoupling

Write this interface before the training loop.

- Put inference behind an API boundary or a dedicated service class; core business logic never imports model code.
- Fallback: on timeout or error the call falls back to the fixed rule. Set a timeout budget.
- Feature flag: wrap the learned call so it can roll out and roll back safely.
- Log inputs, outputs, model version and fallback usage for later evaluation.

## Phase 4: model implementation and training

1. Build a simple baseline first (logistic regression, a small linear model).
2. Reproducibility: fixed random seeds, device-agnostic code, documented array shapes, pinned dependencies, saved artifact with version.
3. Automated evidence: tests for data transforms and the inference schema; an evaluation script that compares the model with the baseline and the rule. No model ships without it.

## Phase 5: handoff to operations

Experiment tracking, a model registry, drift detection, and the evaluation step added to the existing CI pipeline so later commits cannot silently degrade quality.

## Agent workflow

1. Ask the Phase 1 questions and wait for answers.
2. Draft the Phase 2 data contract for approval.
3. Write the Phase 3 decoupling interface and fallback.
4. Deliver a reproducible training script and an evaluation report in Phase 4.
