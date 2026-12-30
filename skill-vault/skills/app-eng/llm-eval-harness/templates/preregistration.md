# Eval preregistration: <system or change name>

Fill this before touching data or code, and commit it next to the fixture (`eval/preregistration.md`). Anything written after the first candidate run is marked as such with a date. A first-time eval needs at least the promise, lever, baseline and bar.

**Date:** YYYY-MM-DD   **Owner:** <handle>   **Reviewer:** <handle, not the author of the system>

## 1. Promise

One plain sentence: what does the system promise, and what does "better" mean?

> <e.g. "Summaries contain every refund deadline from the source ticket and nothing the ticket does not say.">

## 2. Variables

| Kind | Items |
|---|---|
| Lever (exactly one per comparison) | <what changes: prompt v1.2 -> v1.3 / model tier / retriever config> |
| Outcomes (what is watched) | <pass rate per bucket, cost per item, P95 latency> |
| Controls (frozen) | <fixture hash, corpus snapshot, judge snapshot and prompt hash, seeds, temperature, tool set> |

A variable that fits none of these rows means the design is not ready: stop and resolve it.

## 3. Placement and instrument

- Placement: <decision point / risky seam / public claim>
- Instrument: <spot check / smoke / paired / CI gate / benchmark / monitor>
- Item source: <existing eval / real transcripts (HISTORY-IMPLIED) / synthetic dimension grid (SPEC-DERIVED)>
- Graders: <bucket -> grader, deterministic or judge; judge calibration status or N/A>

## 4. Bar (numbers, written before any run)

- Pass condition: <e.g. faithfulness bucket >= 0.90 and no bucket drops more than 2 pts vs baseline>
- Falsifier (what proves the change useless or harmful): <e.g. paired delta interval entirely below 0, or any known-bad control passing>
- Outlier rule: <e.g. items erroring are CANNOT-MEASURE and re-run once; no item removed after seeing results>
- Repeats and variance: <k runs per item; pass@k or pass^k target>
- Cost ceiling for running this eval: <amount, approved by whom>

Machine-readable copy: `eval/bar.json`.

## 5. Baseline

- Baseline system and label: <current production prompt v1.2 / base model>
- Baseline file: `eval/baseline-<label>.json`, fixture hash `<sha12>`

## 6. Known risks to validity

- <contamination, small n, judge drift, mock limitations, distribution mismatch>
