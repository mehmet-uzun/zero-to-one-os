# Inline mode

You implement the plan yourself, task by task, in this session: no worker and no reviewer per task, one fresh-context review of the whole branch at the end. The brief is the spec, the ledger is your memory, the test is the per-task gate, and the final reviewer is the second pair of eyes.

Use it when the user chose inline, no subagent tool exists, or the plan is small and fully specified. A fully specified plan makes inline execution transcription plus testing; a mid-tier model suffices, and the deep tier earns its cost only in the final review. Prefer subagent mode when the user wants a gate per task or the plan is long enough that its last tasks would run on a compacted context.

Setup, ledger, fingerprint and pre-flight are exactly as in SKILL.md (same workspace, same ledger format, so the executor can change mid-flight). Load the test-driven-development method before Task 1.

## Per task

1. **Take the task.** `bash scripts/task-start PLAN_FILE N` prints the brief path and BASE in one call. Read the brief for every task, including ones you remember: memory is a summary, the brief holds the exact values, signatures and test cases. Mark the todo in progress.
2. **Work the steps in order**, red then green. A test step is written and run first; watching it fail is a step, not a formality (a test that passes before the implementation exists is a finding about the test). Every command step has an `Expected:` line: run it, read the output, compare.
   - Matches: next step.
   - The code is wrong: find the cause with a systematic debugging method; never patch the symptom to make the output match.
   - The plan is wrong (contradicts the spec, an earlier task's interface does not match, a command cannot work): rule on the smallest change that satisfies the spec, ledger `Task <N>: Ruling: <finding> | <decision and why>`, continue. Later tasks touching that interface read the ruling from the ledger.
3. **Commit** as the plan's commit steps say. Several commits per task are fine; BASE is what the range is cut from, never `HEAD~1`.
4. **Completion contract.** Before the ledger line, all true with evidence from this session: every test the brief names exists and ran and you read the output; the final test run for the task passed; every `Expected:` line was compared with real output; every deviation has a `Ruling:` line.
5. **Close the task.** `bash scripts/task-done PLAN_FILE N BASE -- <test command>` runs the tests, keeps the full output in the workspace, prints the tail and, only if they pass, appends `Task <N>: complete (commits <base7>..<head7>, tests: <command> -> <result>)`. A failing run records nothing; the task is not complete. Mark the todo done; take the next task.

Bookkeeping rides along with work: one ledger append in the same call as the commit, never a call of its own. Redirect long test output to a file in the workspace and read its tail.

## Final review

Package: `bash scripts/review-package PLAN_FILE MERGE_BASE HEAD`. With a subagent tool, dispatch the deep tier (code-reviewer agent, which pins `opus`, or the change-review method) with the package path, plan and spec paths, the plan's review-focus section verbatim if present, and pointers to the ledger's `Ruling:` lines. Without one, perform that review yourself as a separate pass after the last task, write `Final review: self-review (no subagent tool)` to the ledger and say so in the final message: a self-review by the author is weaker, and the user decides whether it is enough before merge.

Sort the findings before acting. The reviewer's labels are advice; the gate is yours. Re-grade by effect on a reasonable user. Every item the reviewer declined to judge is a ruling you make and ledger: `Final: Ruling: <behavior> | <what a reasonable person gets, and why it stands or is now a finding> | <cost if wrong>`.

- Critical and Important enter ONE fix pass. You are the implementer: for each, write the test that reproduces it, watch it fail, make it pass, then run the whole suite. Ledger: `Final: fixed <finding> | <test> RED to GREEN, suite <N>/<N>`. A fix without a test that failed first is not verified. Do not dispatch a re-review: the covering tests answer "addressed" and the suite answers "broke nothing".
- Minor: ledger as `Final: minor (deferred): <one-liner>` and list under "Deferred minors". Minors never enter the fix pass and are not fixed "while you are in there".
- A finding you decide not to fix is a ruling (`Final: Ruling: <finding> | <why the code stands> | <cost if wrong>`). There is no second fix pass.

Finish exactly as in SKILL.md (Rulings and Deferred minors lists, `ledger-audit --inline`, delete this plan's workspace only, hand off to `finish-branch`).

## Rationalizations to refuse

| Excuse | Reality |
|---|---|
| "I remember what Task N says" | You remember a summary. Read the brief. |
| "The plan's code is right, skip watching the test fail" | A test never seen failing proves nothing. |
| "I will run the full suite at the end instead" | Per-step runs show which step broke it; the end-of-task run is the contract. |
| "The plan is wrong, I will just do the right thing" | Do it and ledger the ruling; unledgered deviation is a secret decision. |
| "I will write ledger lines after a few tasks" | Compaction does not wait. One line per task, with the commit. |
| "I read my own diff, the final review is redundant" | Same author, same blind spots. |
| "Tests should pass, the change was trivial" | "Should" is not evidence; the contract needs the command and its output. |
| "The reviewer said Minor, so it is Minor" | The label may have graded the spec's silence. Grade what the person gets. |
