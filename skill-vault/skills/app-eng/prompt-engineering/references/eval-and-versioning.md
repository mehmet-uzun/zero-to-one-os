# Eval gate, testing and versioning

## Contents
1. Requirements to collect
2. Baseline and eval set
3. One-change loop
4. Small test protocol
5. Builder and tester pass
6. Versioning and A/B
7. Reporting

For a full measurement setup (graders, repeated runs, blind comparison, ledger) use the method in `skill-eval-loop` (`references/measurement-rules.md`); it applies to prompts as well as skills.

## 1. Requirements to collect
Ask only for what the conversation does not already answer. If 3 or more critical items are missing, ask at most 3 questions in one batch; otherwise proceed and list assumptions.
1. Use case: the task, and who or what consumes the output (human, API, another agent).
2. Target model and its constraints (context size, thinking support).
3. Current baseline: the existing prompt, current quality, latency, token cost.
4. Success criteria in numbers; treat user-stated targets as goals to confirm, not universal thresholds.
5. Safety and compliance constraints: personal data, content limits, injection resistance, audit.
Prices come from the user or the provider's current page; never from memory.

## 2. Baseline and eval set
- Never change a prompt without a baseline. Run the current prompt on the eval set first and keep that result.
- Eval set before optimization: at least 10-20 representative cases with expected properties. A 20-case mix: 10 typical, 5 edge, 3 adversarial, 2 out of scope. Record inputs so runs are reproducible. If none exists, build it with the user first; optimizing against impressions is the common failure.
- Add a no-guidance control arm when testing wording: if the control does not show the failure, there is nothing to fix.
- Repeat each variant 5 or more times when outputs vary; read every flagged match by hand; variance is itself a metric (if repetitions disagree on the shape of the answer, the wording does not bind yet).

## 3. One-change loop
1. Baseline run, saved.
2. Diagnose from failures and the analysis block.
3. Apply one change in order of leverage (techniques.md, section 3).
4. Re-run the same eval set.
5. Keep when passes increase, or stay equal and the prompt got shorter; otherwise discard. Never keep a version that loses a previously passing case (no regression).
6. Stop at an iteration ceiling (default 3-5) or when a change fails to move any case.
Overfitting check: "if this case disappeared, would the change still be worth keeping?"

## 4. Small test protocol
For a quick check without the full setup:
- Scenarios: a happy path, an edge case (empty, very large, unusual format), an ambiguous input, an error case, and at least one adversarial input that tries to break the prompt. Minimum 5.
- Save the exact inputs. Score every scenario with one rubric (accuracy, format compliance, helpfulness).
- For each failure write a concrete prompt change, not "improve X".

## 5. Builder and tester pass
After a rewrite, run the prompt verbatim as a tester: follow it literally, document each decision, and report ambiguities, contradictions and missing guidance without improving anything. Fix what the tester reports. At most 3 cycles; if it still fails, redesign instead of patching.

## 6. Versioning and A/B
- Prompts are versioned assets: immutable history, a one-line change note per version, a diff between versions.
- A/B: each case lists `expected_contains`, `forbidden_contains` (violations must be zero), a format regex and a length sanity bound. Change the prompt or the model, never both at once.
- Promote only if the score improves and forbidden-content violations stay at zero. Swapping the model means re-running the baseline suite.
- Simple local layout: `prompts/<name>/v1.md, v2.md`, `CHANGELOG.md`, `eval/cases.json`.

## 7. Reporting
Deliver: the original and the improved prompt side by side; the list of changes with one reason each; measured numbers (cases passed before and after, tokens, latency) or an explicit "not measured"; assumptions; the remaining risks. A claim without a measurement is marked as such.
