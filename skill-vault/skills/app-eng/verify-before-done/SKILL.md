---
name: verify-before-done
description: "Before claiming done, fixed or passing, or before commit/PR: run the proving check fresh, read its output, then claim. Not the bundled /verify. Bitti demeden kanıt, testler geçiyor iddiası"
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Verify before done

Evidence before claims, always: do not say work is done, fixed or passing until a fresh run of the check that proves it, in this turn, shows it.

```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

If you have not run the verification command in this message, you cannot claim it passes. Violating the letter of this rule is violating its spirit.

## When to use

Always, right before:

- any success or completion claim, including paraphrases, synonyms and implications ("should work now", "all set", "that fixes it");
- any expression of satisfaction about the state of the work ("Great!", "Perfect!", "Done!");
- committing, pushing, opening or updating a PR, closing a task, or moving on to the next task;
- passing on a subagent's or a tool's "success" report to the user.

## When not to use

- Writing testable acceptance gates and a done ledger before long or multi-part work: `acceptance-gates`. This skill works at claim time and reads its evidence list from those gates when they exist.
- Verifying someone else's task against its acceptance criteria in a fresh, independent context: the `independent-verifier` agent.
- Building and driving the running app to see a change work: the bundled `/verify`. Its result can be the evidence this skill asks for.
- Hunting defects in a diff: `change-review`. Fact-checking claims in prose: the `claim-verifier` agent.

## The gate

```
BEFORE claiming any status or expressing satisfaction:

1. IDENTIFY: What command or observation proves this claim?
2. RUN: Execute the FULL command (fresh, complete)
3. READ: Full output, check the exit code, count failures
4. VERIFY: Does the output confirm the claim?
   - If NO: state the actual status with the evidence
   - If YES: state the claim WITH the evidence
5. ONLY THEN: make the claim

Skipping any step is not verifying.
```

## Steps

1. **List the evidence you need.** If success criteria were written at the start (`1. <step> → verify: <check>`, or acceptance gates), take them as they are. If not, write them now from the request: one line per criterion, each naming the check that proves it.
2. **Run every check fresh** through the gate. Observe the artifact itself, not a tool's return value: read the file back from disk, request the URL, re-fetch the issue, query the API for the count.
3. **UI criteria need eyes.** Take a screenshot of the relevant state, look at it, and describe what you saw (overflow, clipping, alignment, contrast). "The element is in the DOM" is not evidence for a visual criterion.
4. **Bug fixes:** re-run the original symptom, not only a new unit test. **Regression tests:** prove red-green: write, run (pass), revert the fix, run (MUST FAIL), restore, run (pass).
5. **Delegated work:** an agent's "success" is a claim. Check the version-control diff (`git status`, `git diff --stat`, `git diff`), confirm the changes are the intended ones, and re-run the key check yourself.
6. **Requirements:** re-read the plan or request, make a line-by-line checklist, and mark each line met or not met with its evidence. Passing tests do not prove the requirements are met.
7. **Checks you cannot run** (tool missing, needs credentials or production, too slow): mark them `NOT RUN` with the reason, the alternative check you did run, and the remaining risk. Never report a skipped check as passing.
8. **On failure,** classify it. `FAIL:fixable` is a bounded gap against a stated criterion (test red, wrong path, missing section): fix it and go through the gate again. `FAIL:escalate` means the criterion is ambiguous, there is a security concern, it needs human judgment, or the fix would touch unrelated scope: stop and report it.
9. **Report** with the evidence summary below.

## Claim and evidence

| Claim | Requires | Not sufficient |
|---|---|---|
| Tests pass | Test command output: 0 failures | A previous run, "should pass" |
| Linter clean | Linter output: 0 errors | A partial check, extrapolation |
| Build succeeds | Build command: exit 0 | Linter passing, logs look good |
| Bug fixed | The original symptom re-tested: passes | Code changed, assumed fixed |
| Regression test works | Red-green cycle verified | Test passes once |
| Agent completed | VCS diff shows the intended changes | Agent reports "success" |
| Requirements met | Line-by-line checklist with evidence | Tests passing |
| UI looks right | Screenshot taken and inspected | Element present in the DOM |
| Deployed / live | Anonymous request to the live URL and the delivered response read: `curl -sS -D- -o /dev/null <url>` (status, headers, cache), the form endpoint, 404 behavior | Works locally, the source, the deploy command's exit 0 |
| Config change works | Syntax check (`python3 -m json.tool <file>`, `bash -n <script>`), then the harness shows it loaded (`/hooks`, `/context`, an InstructionsLoaded event); the key exists in the official docs | File saved, a plausible-looking key |
| Artifact does not exist | Searched the project `.claude/` and `*.local.*` files, the user layer and plugin sources (`/plugin`, `/hooks`) | One directory listing, memory |
| Check could not run | `NOT RUN`, reason, alternative, residual risk | Silence, or "passed" |

## Key patterns

```
Tests:        [run the test command] [see: 34/34 pass] "All tests pass"
              not: "Should pass now" / "Looks correct"
Regression:   write → run (pass) → revert fix → run (MUST FAIL) → restore → run (pass)
              not: "I've written a regression test" without the red step
Build:        [run the build] [see: exit 0] "Build passes"
              not: "Linter passed" (a linter does not compile)
Requirements: re-read plan → checklist → verify each → report gaps or completion
              not: "Tests pass, phase complete"
Delegation:   agent reports success → check the VCS diff → verify changes → report actual state
              not: trusting the agent's report
```

## Evidence summary

End multi-step work with one reviewable summary:

```
Success criteria:
- <criterion> → <command or artifact> → exit <code>, <key output line> | PASS | FAIL | NOT RUN
Changed files: <git diff --stat summary>
Commands run: <command> → exit <code> (<n> passed, <m> failed)
NOT RUN: <check>: <reason>; alternative: <what ran instead>; residual risk: <risk>
```

If the summary is long or the user will review it later, also save it as a file or page they can open, not only as terminal output.

## Red flags: stop and run the gate

- Using "should", "probably", "seems to".
- Expressing satisfaction before verification.
- About to commit, push or open a PR without verification.
- Trusting an agent's success report.
- Relying on a partial check.
- Thinking "just this once".
- Being tired and wanting the work to be over.
- Any wording that implies success without having run the verification.

## Rationalization prevention

| Excuse | Reality |
|---|---|
| "Should work now" | Run the verification |
| "I'm confident" | Confidence is not evidence |
| "Just this once" | No exceptions |
| "Linter passed" | A linter is not a compiler |
| "Agent said success" | Verify independently |
| "I'm tired" | Exhaustion is not an excuse |
| "A partial check is enough" | A partial check proves only that part |
| "Different words, so the rule doesn't apply" | Spirit over letter |

## Verification

This skill was applied when every status claim in your final message maps to a check run in this turn, with its exit code or observed result, or is explicitly marked `NOT RUN` with a reason and residual risk.

## Pitfalls

- **Stale evidence.** Output from before the last edit, a cached CI result, or an artifact older than the source proves nothing about the current state. Re-run.
- **Filtered runs.** `-k`, `--only`, a single file or a watch-mode subset proves only that subset. Say which subset ran, or run the full command.
- **Exit code without the effect.** A zero exit code does not prove behavior when the command can succeed without doing the work; check that the expected output or side effect appears.
- **Proxy checks.** Type-check passing is not tests passing; tests passing is not the build passing; local success is not production behavior.
- **Intermediate layers.** A CDN, proxy or cache plugin can rewrite headers, CSP or nonces or serve a stale page. That shows only in the response delivered live, not in the source or the server config.
- **Claim drift in summaries.** A final summary that says more than the evidence showed ("all edge cases handled") is an unverified claim. Trim it to what ran.
