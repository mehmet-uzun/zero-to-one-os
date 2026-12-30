# Eval report: <change> vs <baseline label>

**Date:** YYYY-MM-DD   **Run:** `runs/<run-id>/results.json`   **Harness commit:** <sha>
**Fixture hash:** <sha12>   **Judge fingerprint:** <snapshot / prompt sha12, or N/A>
**Benchmark provenance:** <self-run with this harness / published by ...>

## Bottom line (three sentences minimum)

1. Bar: <the preregistered bar> was <met / not met / not established>.
2. Delta: <+X.X pts> (95% CI <a> to <b>, n = <n>, fixed <f>, broken <k>; exact McNemar p = <p>).
3. Weakest point of this claim: <the caveat that most weakens it>.

## Gate

`check_gate.py` outcome: PASS / FAIL / CANNOT-MEASURE (exit <code>)
Reasons: <copied from the gate output>

## Results by layer and bucket

| Bucket | Layer | n | Baseline | Candidate | Delta (pts) | Grader |
|---|---|---|---|---|---|---|
| <bucket> | deterministic | | | | | `graders/<file>.py` |
| <bucket> | judge (TPR <x>, TNR <y>) | | | | | `graders/<file>.py` |

Layers are reported separately; no blended overall score is used for the decision.

## Items, not averages

- Broken (passed before, fail now): <ids>; reproduced by hand: <id and what happened>
- Fixed: <ids>
- Errors (CANNOT-MEASURE): <ids and cause>

## Cost and latency

| Arm | Cost per item | Total run cost | P50 latency | P95 latency |
|---|---|---|---|---|
| Baseline | | | | |
| Candidate | | | | |

## Number tiers

Every number above is **measured** unless marked **estimated** (derived from a model or sample) or **aspirational** (a target). Tiers are never summed.

## Decision and next step

- Decision: <ship / do not ship / not established: enlarge n / fix the gauge>
- Retired or changed benchmarks: <name, reason, in writing>
- Next experiment (falsifiable): <one sentence>
