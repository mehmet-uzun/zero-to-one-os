# Directory contract and file formats

The bundled scripts and the `llm-eval-gatekeeper` recipe read these shapes. Adapt names to the project, keep the separation.

## Layout

```
eval/                          # the fixed measuring stick; versioned; persists across runs
├── preregistration.md         # promise, lever, controls, bar, falsifier (written first)
├── bar.json                   # machine-readable bar for check_gate.py
├── goldens.jsonl              # versioned cases (or cases.yaml for trace checks)
├── graders/                   # one module per failure bucket
│   ├── schema_compliance.py
│   ├── exact_match.py
│   └── faithfulness_judge.py
├── judge/                     # only when a bucket routes to an LLM judge
│   ├── prompt.md              # judge prompt with PASS and FAIL anchors (train split)
│   ├── calibration.json       # TPR, TNR, kappa, n, snapshot, date (from judge_agreement.py)
│   └── splits/                # train / dev / sealed-test label files
├── drift-suite.yaml           # optional: frozen general-capability items (model or fine-tune changes)
└── baseline-<label>.json      # gate token: frozen results of the current system or base model
runs/
└── <run-id>/
    └── results.json           # one per candidate run; disposable
prompts/                       # optional prompt registry (see prompt-registry.md)
```

Rules:

- No run script writes into `eval/`. A run writes only under `runs/<run-id>/`.
- Every results file, the baseline included, lives at `runs/<run-id>/results.json` first; promoting a run to baseline is a deliberate copy to `eval/baseline-<label>.json`, reviewed like code.
- Golden IDs are held out of any training data, few-shot pool or retrieval index by ID, not by approximate similarity.
- Goldens change only through review; any change produces a new fixture hash, and older baselines stop being comparable.

## goldens.jsonl

One JSON object per line:

```json
{"id": "sum-017", "bucket": "faithfulness", "kind": "regression", "source": "HISTORY-IMPLIED: trace 2026-09-14/af31",
 "input": {"document": "...", "question": "..."},
 "expected": {"must_include": ["refund window is 30 days"], "must_not_include": ["guarantee"]},
 "control": null}
```

- `kind`: `capability` or `regression`.
- `source`: `HISTORY-IMPLIED: <trace or window reference>` or `SPEC-DERIVED: <spec section>`.
- `control`: `null`, or `known-bad` for a deliberately wrong output every grader must fail (store the bad output in `input` or `expected` as the grader needs).
- No real personal data: placeholders such as `alice-example`, `Acme`.

## results.json (per run)

```json
{
  "manifest": {
    "run_id": "2026-10-01-summarizer-v1.3.0",
    "candidate": "prompt summarizer@1.3.0",
    "fixture_hash": "sha256:9f2c...",
    "judge_fingerprint": "judge:<model-snapshot>/prompt:<sha12>",
    "harness_commit": "<git sha>",
    "created": "2026-10-01"
  },
  "items": [
    {"id": "sum-017", "bucket": "faithfulness", "verdict": "pass", "layer": "judge",
     "grader": "graders/faithfulness_judge.py:grade", "control": null,
     "trace_id": "sum-017-a2", "cost_usd": 0.0031, "latency_ms": 1840}
  ]
}
```

- `verdict`: `pass`, `fail` or `error` (grader or harness could not produce a verdict). An error is never coerced to `fail`.
- `layer`: `deterministic`, `judge` or `human`, so layers are reported separately.
- `grader`: module and function that produced the verdict, so any verdict traces back to one check.
- `judge_fingerprint`: `null` when no judge is involved. Any change to judge model or judge prompt changes it.
- Extra fields (scores, messages, rewards for training-data conversion) are allowed; the gate ignores them.

## bar.json

```json
{
  "min_pass_rate": 0.90,
  "max_drop_pts": 2.0,
  "bucket_min": {"schema": 1.0, "faithfulness": 0.85},
  "max_broken": 0,
  "max_error_rate": 0.0,
  "require_control": true
}
```

Written with the preregistration, before any candidate run. `check_gate.py` refuses to decide without at least one of `min_pass_rate`, `max_drop_pts`, `bucket_min`, `max_broken`.

## cases.yaml (trace checks)

```yaml
- id: refund_1042
  bucket: approval
  input: "Refund order 1042, customer says it arrived broken"
  expect: looks up the order before replying; asks approval before refund
  check:
    - trace has get_order before send_reply
    - trace has approval_request before refund
```

Traces live at `traces/<id>.json` (any JSON; tool calls are found by `type: tool_use|tool_call|function_call` with `name`, or a `tool_name` / `tool` field). `expect` is for humans; `check` lines are the test.
