# Goal-test bootstrap

"Improve the error handling" cannot terminate anything, because nothing can say it is finished. Phrase the goal so a program, not a person and not the model, returns true or false.

## Steps

1. **Extract the claim.** Ask what must be true at the end and restate it as verifiable facts: a command exits 0, a file exists, a string appears, a number crosses a threshold. If a part cannot be checked by a program, say so and negotiate it down to what can.
2. **Prefer checks that already exist.** The test suite, linter, build, type checker. A goal test that shells out to the project's own test command is better than one that reimplements it.
3. **Write a short script** (`goal-test.sh`, or `.py` when the checks are easier there) in the project root. It runs every check, prints one line per check with pass or fail, and exits 0 only when all pass. Keep it near 40 lines, runnable in seconds and safe to run repeatedly.
4. **Run it now.** It must fail before the work is done. A goal test that passes on the current state is testing nothing. Show the failing output.
5. **Turn it into gates.** Each check becomes a gate in the ledger: `CHECK:` runs the script (or one check of it), `EXPECT:` is the success marker it prints last.
6. **Offer a loop only if asked.** When the user wants an agent driven until the goal test passes, hand the script to `agent-loop-design` (design) and `goal-loop-stop-hook` (in-session mechanism). Keep three brakes named and visible: the checker outside the model, the stop rule (the test passes), and the budget (attempt cap, optional cost cap).

## Goal object quality bar

Before a goal is registered or handed to a loop, it answers five questions: what concrete thing will be true (an outcome, never an activity), what evidence proves it, what binary or numeric threshold defines success, what is in and out of scope, and what should make the agent stop and ask instead of grinding. A goal that cannot answer one is not ready.

Write it outcome-first: outcome (one sentence), deliverables (literal paths and names), success criteria (each a binary observable with its scenario and evidence named up front), constraints and bounds, then one binding line: `I will stop right away when <the exact observable state that ends this run>`. When that state holds with evidence in hand, deliver and stop; work past it is a defect.

Where the user was silent on a bound the work forks on, set the clearest defensible default from repo evidence and record it as `assumed: <constraint>, <rationale>, <reversible: yes or no>`. List the assumptions in the first report so a wrong default is a one-line veto. Ask the user only for an owner decision (spend, public surface, destructive or irreversible choice, data shape, audience).

Repair activity goals into checkable ones:

| Weak | Repaired |
|---|---|
| "Make checkout faster." | "Checkout API p95 under 250 ms on the documented slow path, proven by `npm run test:checkout` green plus the local benchmark under 250 ms across 3 consecutive runs; out of scope: client changes, new caches." |
| "Keep investigating the review comments." | "Resolve every open change-requesting thread on the PR touching only the affected files and their tests; proven by the targeted test command green and the PR showing zero unresolved change-request threads." |
| "Improve error handling." | "Every handler in `<dir>` returns a typed error for the 3 listed failure inputs; proven by the new tests failing before and passing after." |

Quantify by domain: bug fix as a reproduction captured before and the same case passing after; tests as the exact command plus a run count for flake-sensitive suites; performance as metric, target, method and run count; operations as healthy state, monitoring window, failure threshold and rollback trigger. A threshold no validator checks is decoration; drop it.

## Skeleton

```bash
#!/usr/bin/env bash
# goal-test.sh: exit 0 only when every check passes
set -u
fail=0
check() { name=$1; shift; if "$@" >/dev/null 2>&1; then echo "PASS $name"; else echo "FAIL $name"; fail=1; fi; }
check "unit tests"  npm test --silent
check "lint"        npm run lint --silent
check "build"       npm run build --silent
[ "$fail" -eq 0 ] && echo "GOAL TEST PASSED"
exit "$fail"
```

Adjust the commands to the project. The final marker is printed only after every check passes, so it works as `EXPECT:`.

## Forcing questions

Ask one at a time and offer a recommended answer first.

- What is the single observable DONE?
- What must not be touched?
- Who reviews an escalation, and how fast?
- What is the iteration budget before a human takes over?

## Rules

- The checker never asks the model's opinion; self-review is not a checker.
- Feed the checker's output back verbatim: the failure text is the next prompt.
- A retry is a changed approach. The same attempt again is not a retry.
- An exhausted budget is a terminal state, not a success.
- If the user cannot state done as a check, they do not have a loopable task yet. Say so plainly and suggest an interactive session instead.
- A vague goal is refused, not guessed: return the forcing questions instead of inventing criteria.
