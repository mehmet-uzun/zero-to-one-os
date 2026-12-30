# QA hygiene: attack classes, cleanup receipts, evidence freshness

Three disciplines that make a closed gate trustworthy. They apply to gates whose evidence comes from a real run (a started server, a driven UI, a live call), not to a pure unit-test gate.

## 1. Attack classes, mapped to trigger facts

A class applies when its trigger fact holds for the change. For each applicable class, probe it and record the observed result in the gate evidence. For every other class, record "not applicable" with a one-line reason; silence is not a reason.

| Trigger fact | Class | What to probe |
|---|---|---|
| New or changed input parsing | malformed input | empty, oversized, wrong type, bad encoding, boundary values |
| Untrusted external text reaches a prompt, command or file | prompt injection | text that addresses the agent or tries to approve itself; it must stay data |
| Resumable or long-running flow | cancel and resume | cancel mid-step, resume, resume twice; no duplicate side effects |
| Generated or cached artifacts | stale state | change the source, confirm the artifact is rebuilt, not served from cache |
| Uncommitted user files in scope | dirty worktree | run with local edits present; they are neither lost nor swept into the result |
| Long external command | hung or long commands | timeout fires, child processes die, partial output is not read as success |
| New or timing-sensitive test | flaky test | repeat 3 or more times (more for timing), compare; a pass that flips is a fail |
| Success is claimed from a log or exit code | misleading success output | read the artifact or target system itself; a mocked or simulated step is fixture data |
| Interrupts during an operation | repeated interruptions | interrupt twice at different points; state stays consistent |

Keep one observation record per probed class: class, scenario (the literal command or input), observed result, evidence path. A gate whose class list is empty without "not applicable" lines is not closed.

## 2. Cleanup receipts

Every resource a check spawns gets a paired teardown, registered the moment it is created: process ids, terminal multiplexer sessions, bound ports, containers, browser contexts, helper workers, temporary files and directories, check-only environment variables.

1. Register the teardown as its own to-do or ledger line when the resource starts (`cleanup: stop server pid for G3, verify the pid is gone`).
2. Execute it and confirm: a signal-zero probe on the pid fails, the port listing is empty, the session list no longer shows it.
3. Put a one-line receipt next to the evidence, for example `cleanup: stopped pid 4121; session qa-g3 closed; temp dir removed`.
4. No receipt, no PASS. A leftover live resource makes the gate blocked, not met. Clean up, add the receipt, then continue.

Scope: tear down only what this task created, identified by the pid, name or path you recorded at creation. Never sweep by pattern (`pkill node`, a glob over a shared temp directory). Remove files and directories with `trash` on the exact recorded path; do not use recursive force-delete. A resource the user started is theirs and is never in the receipt.

## 3. Evidence freshness bound to content

Evidence that a check passed describes one state of the work. Bind it to that state instead of to a date or to "since the last edit":

- For committed work, record the tree hash with the evidence: `git rev-parse HEAD^{tree}` (first 12 characters). Also require a clean tracked state: `git status --porcelain --untracked-files=no` prints nothing.
- Evidence is stale only when tracked content changed, meaning the tree hash differs. A new commit with an identical tree, a rebase that lands the same tree, or a changed untracked scratch file does not invalidate it.
- When it is stale, re-run only the gates whose inputs changed and stamp the new run. Never relabel old output with the new hash, and never regenerate every piece of evidence out of habit.
- An automatic runnable gate already binds evidence to its definition digest (see [gate format](gates.md)). The tree hash adds a second binding for manual gates and for evidence that depends on the code under test. Write it in the evidence text: `<observation> @tree:<hash12>`.

## 4. Where this plugs into the main flow

- Step 4 (write the ledger): add the applicable attack classes as extra gates or as lines of the relevant gate, with the "not applicable" lines.
- Step 8 (close gates): a gate that started a resource is closed only with its cleanup receipt.
- Step 10 (verify independently): hand the verifier the class list and the tree hash so it checks the same state.
