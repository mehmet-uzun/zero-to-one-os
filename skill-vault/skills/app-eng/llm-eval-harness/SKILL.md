---
name: llm-eval-harness
description: "Deciding and building evals for an LLM app, prompt, agent or model: which eval when, error analysis, golden set, per-bucket graders, calibrated LLM judge, frozen baseline, regression gate, prompt registry. eval düzeneği kurma, LLM hakem kalibrasyonu, prompt regresyonu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# LLM eval harness

Decide whether an LLM, prompt, agent or retrieval change needs an eval and which one, then build a repeatable harness: failure buckets from real errors, a versioned golden set, one deterministic-first grader per bucket, a calibrated judge only where needed, a frozen fingerprinted baseline, and a three-way regression gate. An eval is a claim you can defend under hostile review: fix the bar before looking, hold everything but the lever constant, distrust the instrument first, and report the number that hurts.

## When to use

- "Did my prompt, model, tool or retrieval change help or break anything?", before a migration, prompt rewrite, model swap or fine-tune.
- Building a golden set from logs or traces, writing graders, calibrating an LLM judge against human labels, or putting an eval into CI.
- Choosing between models or agent setups with measured quality, cost and latency; managing prompt versions with eval-gated promotion.
- Reading an eval result and deciding whether a delta is real.

## When not to use

- An independent PROMOTE or REJECT verdict on a finished candidate: `llm-eval-gatekeeper` (it runs this harness from a separate context).
- Testing a skill file or its trigger wording: `skill-eval-loop`; router trigger accuracy: `routing-eval`; an MCP server's usefulness: `mcp-server-eval`.
- Designing retrieval itself (chunking, embeddings, rerank): `rag-pipeline`. Classical predictive models: `ml-model-evaluation`.
- Writing the prompt text: `prompt-engineering`. Writing the LLM-calling code: `llm-api-integration`.
- Ordinary unit tests of deterministic code: the project's normal test suite.

## Requirements

- `python3` 3.8+ for the bundled scripts (standard library only). Optional: PyYAML for YAML case files; `jsonschema` for schema graders.
- Human labels for any bucket graded by an LLM judge: at least 100 items.
- Optional and paid: an LLM judge from a different model family than the model under test. Before any run that calls a paid model, estimate the cost (items × calls per item × tokens × price, measured on a few items) and get explicit approval.

## Steps

### 0. Does this need an eval, and which instrument?

An eval is needed when the output varies (model, prompt, retriever), will change again and a quiet regression would cost something, or a decision or public claim is coming. If none holds, spot-check by hand and stop. Otherwise size the instrument to the stage:

| Stage | Instrument | Smallest useful version |
|---|---|---|
| Exploring prompts and models | Spot check | 10 inputs, read them |
| First working version | Smoke eval | 20-50 real inputs, code-graded; this run becomes the baseline |
| Changing one thing | Paired eval vs baseline | Same items in both arms, per-item diff, bar written first |
| Merging or shipping | CI gate | Held-out items, three-way outcome, a known-bad item that must fail |
| Comparing or claiming publicly | Benchmark | Versioned dataset and harness, intervals, written report |
| In production | Monitor | The same graders on sampled live traffic |

Build the first eval at "first working version": earlier, the system is still in flux; later, twenty unattributed changes sit behind it.

### 1. Preregister before touching data

Copy [templates/preregistration.md](templates/preregistration.md) next to the fixture and fill it: the promise in one sentence, the lever (one per comparison), the frozen controls, placement, instrument, and the bar in numbers with the falsifier and the outlier rule. Write the bar to `eval/bar.json` as well. A bar decided after seeing results is not a bar.
If the user is unsure, run a short interview with a recommended default for each answer: what is being evaluated; where the inputs come from (an existing eval, real transcripts or logs, or synthetic generation); how each output is graded; and a runnable script with a measured cost per run. Get explicit sign-off on inputs, grading and cost before producing the eval.

### 2. Error analysis: failure buckets from real failures

- **From traces:** read at least 100 real traces and tag failures in your own words (open coding), then collapse the tags into 4-8 named failure buckets (axial coding). Fewer than 4 means the pass was shallow; more than 8 means buckets need merging. A single-surface task (strict-schema extraction) may honestly land at 1-2 buckets with sub-metrics.
- **Bootstrapping an agent suite:** up to 20 real failures, each written as one line (input, the one behaviour that should have happened). A user correction after a run is the strongest signal. With no logs yet, add trace logging first and seed with the failures the user remembers; a small honest suite beats a large invented one.
- **No traces at all:** synthetic cases from a dimension cross-product (task type, difficulty, edge case, persona); free-form generation clusters around what is easy to write.
- Label every case `HISTORY-IMPLIED` (cite the trace) or `SPEC-DERIVED` (inferred from the spec only); never present one as the other. Rewrite real people, companies and data to placeholders before a case is committed.
- Prioritize buckets by frequency × severity × value.

### 3. The golden set

Versioned like code in `eval/goldens.jsonl` (layout and fields: [references/directory-contract.md](references/directory-contract.md)). Cover the negative space (cases where the right answer is to refuse, ask, or return nothing) and edge cases, not only the happy path. Separate capability cases (can it do something new) from regression cases (does what worked still work). Add at least one known-bad control: a deliberately wrong output that every grader must fail. Write each case in the user's voice and from intent: what any correct solution must do, not a transcript of one observed run. Keep golden IDs out of any training or few-shot data by ID.

### 4. Graders: one per bucket, deterministic first

- Push every check that can be code into code: exact match after normalization, regex, JSON schema, execution against tests, trace rules (`scripts/check_traces.py`: `trace has X`, `trace has X before Y`, `trace lacks X`). Decompose free text into required facts present, forbidden content absent, and format before any judge sees it. Aim for roughly 80% deterministic, 20% judged.
- An LLM judge only for genuinely subjective criteria (tone, faithfulness, which answer is better), binary PASS/FAIL with few-shot PASS and FAIL anchors, never a 1-10 scale.
- One grader per bucket; report layers (deterministic, judge, human) separately, never as one blended number.
- Size each assertion with the substitution test: every reasonable correct implementation passes, a plausible wrong or lazy one fails. Assert user-visible behaviour and the artifact, not internal mechanics (sub-agent names, internal tool counts).
- Execution graders run model-generated code only inside an isolated, network-less sandbox with no credentials; a timeout is not a security boundary.
For generated plans or assignments add a feasibility judge with blocker codes, and let evidence beat the agent's own summary ([references/graders.md](references/graders.md)). Templates and criterion types per output kind: [references/graders.md](references/graders.md).

### 5. Calibrate judges, or state N/A

Every judge-graded bucket needs, before its verdicts count: at least 100 human labels split train (few-shot), dev (prompt iteration), and a sealed test split used once; TPR and TNR reported separately (`scripts/judge_agreement.py`); the judge model pinned to a snapshot; a different model family than the model under test; recalibration on any judge change and quarterly. A judge below the agreed bar (start at 0.85 on both) is advisory-only: it flags items for human review and never gates or counts in a pass rate. An all-deterministic harness writes "Judge calibration: N/A, all graders deterministic". For cost, a small classifier may answer first with the general judge as fallback, calibrated as one unit. Protocol, bias correction and the cascade: [references/judge-calibration.md](references/judge-calibration.md).

### 6. Freeze and baseline

Hash the fixture (`scripts/hash_fixture.py eval/goldens.jsonl`), record it with the judge fingerprint and harness commit in the manifest, run the full harness on the current system (or base model), and write `eval/baseline-<label>.json`. That file is the gate token: no baseline, no comparison. `eval/` is the fixed measuring stick and persists; `runs/<run-id>/` is disposable; no run script ever writes into `eval/`. For model or fine-tune changes, also freeze a capability-drift suite (frozen general benchmarks plus domain-adjacent items).

### 7. Run under hard rules (a run that breaks one is not a result)

- Pass the pre-run gates first (judge preflight, answer-key isolation, lever really on) and keep generation failures, output exhaustion, judge failures and quality failures apart: [references/run-integrity.md](references/run-integrity.md).

- Freeze the fixture: same items, corpus snapshot, seeds and judge; only the lever varies.
- Prove the treatment arm is live (the new prompt or model was actually called) before reading scores.
- Three-way outcome per item and per run: PASS, FAIL, CANNOT-MEASURE. A crash, a missing baseline or a fingerprint mismatch is CANNOT-MEASURE, never FAIL and never PASS.
- If every case fails the same way, suspect the environment (stale build, auth, wrong endpoint) before the cases; fix it and re-run one case first.
- Verify the verifier: the known-bad control must go red before any green is trusted. For conditional or negative assertions, confirm the precondition actually happened; a "never called X" pass means nothing if nothing was called.
- Repeat to show spread. pass@k (at least one of k succeeds) for capability, pass^k (all k succeed) for reliability; example bars: capability pass@3 >= 0.90, release-critical regression pass^3 = 1.00. Record cost and latency per item.

### 8. Gate

`scripts/check_gate.py --baseline eval/baseline-<label>.json --candidate runs/<id>/results.json --bar eval/bar.json` exits 0 PASS, 1 FAIL, 2 CANNOT-MEASURE. It refuses mismatched fixture or judge fingerprints, different item sets, errors, a passing known-bad control, an absent bucket named in the bar, or a missing bar. For graded per-item scores (iterative optimization), add `--score-field score --require-gain --no-item-regression` so a mean gain cannot hide one regressed item ([references/statistics.md](references/statistics.md)). Starting thresholds per task type (calibrate to the use case): classification or extraction 95% exact match; structured output 100% schema-valid; judged summarization 0.85; open-ended generation 80% human approval; every bucket at or above its baseline unless the bar says otherwise. For retrieval, fix the lowest metric first; context relevance below 0.80 is a retrieval problem, not a prompt problem.

### 9. Read the result, in this order

1. Did it run? Exit code before score; the negative control failed.
2. Against the written bar, not against hope. Above: candidate win. Below the falsifier: rejected. Between: not established.
3. Bigger than noise? `scripts/paired_bootstrap.py` gives the paired interval on the delta (and exact McNemar for pass/fail, or for a graded field binarized with `--pass-at`). An interval that includes 0 means "not established", never "no effect".
4. Items, not averages: read the broken items first and reproduce one flip by hand; flat averages can hide a fix and a break.
5. Surprised by 0%, 99% or a thirty-point jump? It is a harness bug until proven otherwise; never tune the system against a suspect gauge.
6. Say it in the four-outcome language (improved, regressed, unchanged, insufficient evidence) and only for runs with the same fixture, variants and judge; a win at small n that flips at larger n is retracted, not averaged.
7. Layers and cost separately: a win that doubled cost is a trade, not a win.
Statistics minimums (intervals, effect sizes, paired tests, multiple comparisons, subgroup sizes): [references/statistics.md](references/statistics.md).

### 10. Report, then feed the loop

Fill [templates/eval-report.md](templates/eval-report.md): at least the bar and whether it was met; the delta with interval, n and flip counts; the caveat that most weakens the claim. Label numbers measured, estimated or aspirational and never sum across tiers; say when a benchmark is self-run. Then keep the flywheel turning: read fresh traces weekly, turn every new failure into a case, classify each fixed failure (codify, prompt fix, spec gap, routing miss), fix the biggest bucket, re-run. Case calibration and the improvement loop: [references/case-calibration.md](references/case-calibration.md). Prompt versions and promotion: [references/prompt-registry.md](references/prompt-registry.md). Model, agent and benchmark comparisons: [references/comparisons.md](references/comparisons.md).

## Verification

- `eval/` holds the goldens, graders, `bar.json`, the preregistration, and a baseline whose manifest carries the fixture hash (and judge fingerprint when a judge is used).
- Each failure bucket has exactly one grader; deterministic ones are code; each judge has TPR and TNR on a sealed split, or the N/A statement is written.
- `check_gate.py --max-drop-pts 0` returns PASS on the baseline compared with itself, and CANNOT-MEASURE on a copy where the known-bad control is flipped to pass (proves the gate is live).
- The report states the bar, delta, interval, n, flips, cost, and the weakest caveat; no blended single score.

## Pitfalls

- **Metric first:** a dataset and scale picked before the promise is written.
- **Post-hoc bar:** the threshold set after the result is known.
- **Blended score:** one number hides which bucket or layer moved.
- **Oracle judge:** an uncalibrated judge, one accuracy number instead of TPR and TNR, a judge from the same family as the model under test, or an unpinned "latest" judge.
- **Fixture drift:** comparing across different items, corpora, caches or snapshots; the fingerprint check exists for this.
- **Silent crash:** a harness error recorded as a score; a cache read that never exercises the write path.
- **Vacuous green:** a conditional or negative assertion passing because its precondition never happened.
- **Calibrating toward green:** loosening, deleting or converting a case so a known-bad output would pass. A red is the deliverable; classify it, keep it, and document it.
- **Run until green:** re-running a noisy eval until one run passes; tuning on the held-out items the gate uses.
- **Rubric-author bias:** whoever built the system also wrote the rubric alone.
- **Unreachable judge = 0%.** A judge outage recorded as not-attempted answers; preflight the judge and exit before the batch.
- **Answer key in reach.** The system under test can read the reference answers or scorers; the run is not comparable.
- **Exhausted output scored as wrong.** A length stop is incomplete, not low quality.
- **Ignoring cost and latency** while chasing pass rates; flaky graders inside release gates.

## References

- [references/directory-contract.md](references/directory-contract.md): `eval/` and `runs/` layout, goldens and results formats, manifest, bar file.
- [references/graders.md](references/graders.md): grader templates, criterion types per output kind, trace rules, feasibility judge with blocker codes, evidence precedence and provenance, assertion sizing, drift suite, code-execution safety.
- [references/judge-calibration.md](references/judge-calibration.md): calibration protocol, bias correction, judge formats, panel integrity, cheap-first judge cascade.
- [references/statistics.md](references/statistics.md): sample sizes, intervals, paired tests, multiple comparisons, pass@k.
- [references/case-calibration.md](references/case-calibration.md): red is signal, reproduce then reclassify, stale-golden patch files, honesty labels, fail-improve taxonomy, improvement loop.
- [references/prompt-registry.md](references/prompt-registry.md): file-based registry, governed iteration, prompt A/B, rollback.
- [references/comparisons.md](references/comparisons.md): model selection, agent head-to-head, standard benchmarks, re-evaluation triggers, prompt-rule ablation, replay of recorded calls against candidate models.
- [references/run-integrity.md](references/run-integrity.md): gates before the run, result classes, comparison language.
- Scripts (all `--help`, stdlib, readable non-zero exits): `check_gate.py`, `paired_bootstrap.py`, `judge_agreement.py`, `hash_fixture.py`, `check_traces.py`. Tests: `python3 -m unittest discover -s tests -v` from this folder.
- Templates: [templates/preregistration.md](templates/preregistration.md), [templates/eval-report.md](templates/eval-report.md), [templates/bar.json](templates/bar.json), [templates/cases.yaml](templates/cases.yaml). Copy into the project; never edit in place.
