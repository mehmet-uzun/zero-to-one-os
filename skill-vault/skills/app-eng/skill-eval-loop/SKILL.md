---
name: skill-eval-loop
description: "Measure whether a skill works: realistic test prompts, with-skill vs baseline runs, blind A/B of two versions, trigger accuracy, description optimization. TR: skill'i test et, skill eval, skill tetiklenmiyor, sürüm karşılaştırma, benchmark."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

Measure an existing skill against a written bar, improve it from evidence, and stop when the evidence stops improving. Writing the skill itself is `skill-authoring`; this skill starts when a draft exists.

## When to use
- A skill was written or edited and you need to know whether it helps, with numbers.
- Two versions of a skill need a fair comparison.
- A skill does not fire when it should, or fires when it should not (description optimization).
- A rule or discipline skill must be checked for actual compliance.

## When not to use
- Writing or restructuring the skill text: use `skill-authoring`.
- Evaluating a single prompt or an application prompt: use `prompt-engineering`.
- Tiny wording edits where a read-through suffices.

## Requirements
- `python3` (stdlib only for the viewer, benchmark and compliance scripts; `pyyaml` for `scripts/quick_validate.py`).
- A harness that can spawn subagents for with-skill and baseline runs. Without subagents, run cases yourself one by one and say the evidence is weaker.
- Description optimization, compliance runs and improvement calls use the `claude` CLI in headless mode (`claude -p`): paid model usage. Estimate the number of calls first and tell the user.
- Optional: a browser (the viewer has a `--static` mode that needs none), `git worktree` for comparison mode.
Scripts are run from the project that contains the skill, with this directory on `PYTHONPATH`, e.g. `PYTHONPATH=<this skill dir> python3 -m scripts.aggregate_benchmark ...`. `<this skill dir>` is the folder holding this SKILL.md.

## Steps
1. **Write the bar first.** Fill `evals/bar.md` next to the skill: the promise, the baseline (no skill for a new skill; a snapshot copy `cp -r <skill> <workspace>/skill-snapshot/` for an edit), the numeric threshold, the falsifier, the iteration and cost ceilings. Read `references/measurement-rules.md`. Verify: the bar exists before any run.
2. **Write 2-3 realistic test prompts** the kind a real user types (specific, with file paths, names and context): mix casual and precise phrasing, and make at least one an edge case (malformed input, unusual request, ambiguous instruction). Prefer cases derived from real use (a user correction after the skill ran); label each HISTORY-IMPLIED or SPEC-DERIVED. Save to `evals/evals.json` (schema in `references/schemas.md`). Confirm the set with the user.
3. **Spawn all runs in the same turn**, with-skill and baseline per case, into `<skill>-workspace/iteration-N/eval-<id>-<name>/{with_skill,without_skill|old_skill}/outputs/` (repeat runs of one config go in `run-1/`, `run-2/` subfolders). Write `eval_metadata.json` per case. Save each subagent's `total_tokens` and `duration_ms` to `timing.json` the moment the notification arrives; it is not stored anywhere else.
4. **Draft assertions while runs are in progress.** Objective, discriminating, descriptively named. Subjective outputs (tone, design) get human review instead of forced assertions. Before trusting them, send one known-bad output through them: it must go red.
5. **Grade.** Spawn a grader (`agents/grader.md`) per run, or grade inline; programmatically checkable assertions get a script. `grading.json` must use the fields `text`, `passed`, `evidence`. A run that crashed or has no baseline is CANNOT-MEASURE, not a score.
6. **Aggregate and analyze.**
   `PYTHONPATH=<this skill dir> python3 -m scripts.aggregate_benchmark <workspace>/iteration-N --skill-name <name>` writes `benchmark.json` and `benchmark.md` (pass rate, time, tokens, mean +- stddev, delta). Then do an analyst pass with `agents/analyzer.md` ("Analyzing Benchmark Results"): non-discriminating assertions, high-variance cases, time and token trade-offs, vacuous passes (see rules).
7. **Show the human the outputs before revising.** `python3 <this skill dir>/eval-viewer/generate_review.py <workspace>/iteration-N --skill-name <name> --benchmark <workspace>/iteration-N/benchmark.json` (add `--previous-workspace <workspace>/iteration-N-1` from iteration 2 on; `--open` opens the browser; `--static out.html` writes a standalone file and feedback downloads as `feedback.json`). Run it in the background and stop it when done. Empty feedback means the case was fine.
8. **Improve from evidence.** Generalize from the feedback instead of patching the visible cases; keep the prompt lean (read transcripts for wasted work); explain why, not louder MUSTs; when every run wrote the same helper script, bundle it under `scripts/`. Cluster failures by root-cause class and fix the largest cluster first (`references/measurement-rules.md`, section 8).
9. **Iterate with a ledger.** Re-run all cases into `iteration-N+1` including baselines, append one row to `ledger.tsv` (iteration, pass rate, passed, cost, keep/discard/crash). Each iteration must move at least one assertion from fail to pass; a version that scores below the previous iteration is not shipped; stop at the iteration ceiling (default 5) and return to the user.
10. **Validate on held-back cases** never used during iteration, then run the structure check `python3 <this skill dir>/scripts/quick_validate.py <skill dir>`.
11. **Optional modes** (read `references/modes.md`): blind A/B of two versions, compliance mode for rule skills, trigger eval set and description optimization (`scripts/run_loop.py`).
12. **Several improvement rounds on the body**, with bounded edits, a held-out no-regression gate and a staged diff instead of hand iteration: run the `z2o-os:skill-optimize` workflow (it never writes the live file).

## Verification
- `evals/bar.md` existed before the first run and the final report states whether the bar was met.
- Every reported number comes from a run directory that still exists; CANNOT-MEASURE runs are listed, not averaged.
- The final report has: bar and verdict, with-skill vs baseline pass rate with spread and n, the assertions that did not discriminate, the ledger, and the caveat that most weakens the claim.

## Pitfalls
- Spawning with-skill runs now and baselines later: they must run together so conditions match.
- Reading a green as success when the condition the assertion depends on never happened (vacuous pass).
- Loosening an assertion or deleting a case to turn a red green; tuning on the held-back set; running until green.
- Treating one noisy run as a result; spread wider than the effect means more runs, not a conclusion.
- Trigger queries that are too easy (obvious negatives) or too trivial (one-step tasks the model does without any skill).
- Overfitting the description to the eval queries: the optimizer picks by held-out test score for this reason.
- Forgetting cost: description optimization is hundreds of headless model calls.

## References
- `references/measurement-rules.md`: bar, three-way outcome, vacuous passes, ledger, loop invariant, micro-test.
- `references/modes.md`: A/B, compliance, trigger set and description optimization, environment notes.
- `references/schemas.md`: JSON shapes for evals, grading, benchmark, timing, comparison, analysis.
- `agents/grader.md`, `agents/comparator.md`, `agents/analyzer.md`: subagent instructions; `scripts/compliance_check.py` and `assets/compliance-*.json*`: compliance mode.
