# Measurement rules

Rules that keep an eval result honest. Read before the first graded run and again before reading any result.

## Contents
1. Write the bar first
2. Three-way outcome
3. Verify the verifier
4. Vacuous passes
5. Never bend the eval to get green
6. Cases from real use
7. Reliability metrics
8. Failure root-cause classes
9. Iteration ledger and loop invariant
10. Wording micro-test

## 1. Write the bar first
Before any run, write down in `evals/bar.md` (next to `evals.json`):
- the promise: one sentence on what "better" means for this skill;
- the baseline: no skill (new skill) or the snapshot of the old version (edit);
- the threshold in numbers (e.g. pass rate with skill at least 0.2 above baseline) and the falsifier (what result proves the change useless);
- the outlier rule (how a flaky run is treated).
A threshold chosen after seeing results is an opinion, not a result.

## 2. Three-way outcome
Every run ends as PASS, FAIL or CANNOT-MEASURE. A crash, a timeout, a missing baseline, a mismatched fixture or an empty transcript is CANNOT-MEASURE: it is never counted as PASS and never as FAIL. Re-run it or fix the harness; do not average it in.

## 3. Verify the verifier
- Run a known-bad output (empty file, wrong answer, the no-skill output) through the grader first. It must go red. If it passes, the assertion is too loose.
- Gut check per assertion: can you picture a plausible wrong output that this assertion fails? If not, rewrite it.
- Substitution test: would a reasonable alternative implementation of what the user asked for still pass? If not, the assertion pins a choice the prompt left open (too tight). If a lazy non-solution passes, it is too loose.
- Smoke-test the environment with ONE case before a batch. If every case fails the same way, suspect the environment or harness, not the skill.

## 4. Vacuous passes
- Conditional assertions ("when X happened, the agent did Y") pass in two cases: Y happened, or X never happened. Read the transcript and confirm the precondition actually occurred.
- Negative assertions ("did not call tool T wrongly") pass when T was called correctly and when T was never called. Confirm the call exists before believing the pass.
- Assertions that pass in both configurations (with skill and baseline) do not measure the skill; report them as non-discriminating.

## 5. Never bend the eval to get green
- Do not loosen an assertion, delete a failing case, or drop to "build only" to turn a red into a green.
- Classify each red: real skill gap, harness or environment problem, or noise. Keep real gaps red and fix the skill. Mark harness reds in the case description and fix the harness.
- Do not run until green and do not tune the skill against the held-out cases. A change that raises the score only by fitting the cases you are looking at is overfitting; ask "if this case disappeared, would the change still be worth making?"

## 6. Cases from real use
Best cases come from real invocations, not from the spec:
- a user correction after a skill ran is the strongest signal; make it a case and label it HISTORY-IMPLIED;
- cases inferred from SKILL.md alone are labeled SPEC-DERIVED; never present them as usage evidence;
- if no real history exists, say so instead of inventing "typical" cases;
- a case where the skill fired on the wrong request (or failed to fire) is a routing miss: it belongs in the trigger eval set, not in the output benchmark;
- replace real names, companies and deals with placeholders (alice-example, acme-example) before the case is stored.

## 7. Reliability metrics
- pass@k: at least one success in k attempts. pass^k: all k attempts succeed.
- Use pass@3 for capability ("can it do this at all"). Use pass^3 for anything that must be reliable.
- Report mean and spread (the aggregate script gives mean +- stddev). When noise is wider than the effect, there is no result yet; add runs.

## 8. Failure root-cause classes
Cluster the failures from transcripts and fix the largest cluster first:
instruction misunderstood, wrong output format, lost context, tool misuse, constraint violated, uncovered edge case.
Read the execution traces, not only the outputs, and look for three instruction faults in particular:
- vague instruction: the agent guessed or each run took a different shape; make it concrete;
- instruction that did not apply: the agent followed it where it did not fit the case; state when it applies;
- too many options without a default: the agent stalled, asked, or picked differently per run; name the default and when to deviate.
A fix for one class often needs a different form than a fix for another (see skill-authoring: match the form to the failure).

## 9. Iteration ledger and loop invariant
Keep `<workspace>/ledger.tsv`, one row per iteration:
`iteration  pass_rate  passed  cost_tokens  decision  note` with decision in `keep | discard | crash`.
- Iteration 0 is the unchanged baseline.
- Keep a change when passed assertions increase; keep an equal score only if the skill got simpler; otherwise discard.
- Loop invariant: each iteration must move at least one assertion from fail to pass. If one does not, stop at the ceiling and return to the user with the ledger.
- No-regression law: a new version that scores below the previous iteration on the same cases is not shipped.
- Validate the final version on held-back cases never used during iteration.
- Always set an iteration ceiling (default 5) and a cost ceiling; never loop unbounded.

## 10. Wording micro-test
To test one wording change cheaply before full runs: one fresh-context sample per call, a realistic surrounding context, a no-guidance control arm (if the control does not show the failure there is nothing to fix), 5 or more repetitions per arm, and manual reading of every flagged match. Variance is a metric: if repetitions disagree on the shape of the answer, the wording is not binding yet.
