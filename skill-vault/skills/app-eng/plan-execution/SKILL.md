---
name: plan-execution
description: "Execute a written implementation plan task by task with a fresh worker and review per task and a resumable ledger. TR: planı uygula, görev görev yürüt, kaldığı yerden devam."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Plan execution

Finish a written implementation plan from start to end without stopping to ask. Two modes share one workspace and one ledger, so the executor can change mid-flight: **subagent mode** (a fresh worker and a fresh review per task) and **inline mode** (you implement, one fresh review at the end).

## When to use

- A plan file exists (tasks with steps, expected outputs, commits) and the user wants it carried out.
- A session was interrupted or compacted and the plan must resume where it stopped.
- Tasks are mostly independent. Tightly coupled tasks: execute inline, or revisit the plan.

## When not to use

- No plan yet: write one first (the implementation-plan skill), then come back.
- Splitting independent work across parallel agents right now: `parallel-agent-dispatch`. Plan tasks run sequentially here, one implementer at a time, never in parallel (they would conflict).
- Writing a reusable multi-agent script: `workflow-script-authoring` (library).
- A single bug or small edit: just do it with a test.

## Requirements

- `git` and `bash` (the scripts in `scripts/`). No network, no keys.
- Subagent mode needs a subagent tool. Without one, use inline mode and say so; never fabricate a dispatch.
- Optional companions: `git-worktree` (isolated checkout), `scoped-task-worker` (worker agent), `independent-verifier` and `code-reviewer` (reviewers), the test-driven-development method, `finish-branch`.

## Mode

| | Subagent mode | Inline mode |
|---|---|---|
| Worker | fresh worker per task | you, in this context |
| Review | spec plus quality review after every task, then one whole-branch review | one fresh whole-branch review |
| Cost | one fresh context per task and per review | one context plus one reviewer |
| Choose when | the user wants a gate per task, or the plan is long enough that late tasks would run on a compacted context | the user chose inline, a subagent tool is missing, or the plan is small and fully specified |

Inline details: [references/inline-mode.md](references/inline-mode.md).

## Rules for both modes

- **Start only on plan approval.** Execution starts after a reply that approves this plan (or the user's own request to execute it); a reply that only waives questions or says "continue" does not start execution. Approval also covers the plan's commit steps: make them on the work branch, so `task-done` and `review-package` get a commit range; push, merge and publish stay the user's call (Finish step 5).
- **Do not pause between tasks.** No "should I continue?" and no progress summaries. Narrate at most one short line between tool calls; the ledger carries the record.
- **Rulings, not stalls.** Conflicts, ambiguities, plan defects: decide, and record `Ruling: <what you decided> | <why> | <what it costs if wrong>` in the ledger, with an optional trailing `| scope: architectural` when the ruling settles a module boundary, a dependency direction or a public contract. The spec is the binding authority, the plan is its argument, your judgment settles what neither answers. A deviation without a ruling is a decision made in secret.
- **Only four things stop you:** an irreversible or destructive operation; a security-sensitive action; a side effect outside this worktree that normally needs asking (merge, push to a shared branch, publish); a plan so broken that every path forward is a guess.
- **Evidence over claims.** A task is done only with the command and its output from this session. The default verdict of any review is NEEDS WORK until evidence says otherwise.
- **Hand artifacts over as files.** Briefs, reports and diffs go by path. Pasted history stays in your context for the rest of the session and is re-read every turn.
- The controller never fixes findings itself, and never dispatches a worker or reviewer that spawns more subagents.

## Steps

1. **Isolated workspace.** Use `git-worktree` or verify one. Never start on main or master without explicit consent. In a repository with no commits, make a root commit first, then open the work branch and use the root commit as BASE.
2. **Plan workspace and ledger.** `bash scripts/plan-workspace PLAN_FILE` prints the plan's git-ignored directory (`<repo>/.plan-exec/<plan-name>/`). If `progress.md` there starts with `# Plan ledger - plan: <this plan>`, tasks with a `Task <N>: complete` line are DONE: do not redo or re-dispatch them, resume at the first task without one. A task whose last line is a fix round is mid-loop: resume at the next round. After compaction trust the ledger and `git log`, not memory. A ledger naming another plan belongs to that plan: leave it, start your own. A fresh ledger's first line is `# Plan ledger - plan: <plan path>`.
3. **Fingerprint the plan.** `bash scripts/plan-fingerprint PLAN_FILE` records its SHA-256. If a later run prints `CHANGED`, earlier approval and the pre-flight scan no longer hold: re-run step 4, then `--accept`.
4. **Read once, then pre-flight scan.** Read the plan (context, global constraints) and the spec it names; a plan with no reachable spec gets a ledger note, and rulings are provisional. Create one todo per task. Run the scan in [references/preflight.md](references/preflight.md): size tier, interface table, migration and rollback rule. Write the table to the ledger and rule on every conflict before Task 1.
5. **Subagent mode: the task loop** (below). **Inline mode:** [references/inline-mode.md](references/inline-mode.md).
6. **Final whole-branch review** (below).
7. **Finish** (below).

## Subagent mode: the task loop

### Model selection
Always set the model explicitly when dispatching; an omitted model inherits the session's, often the most expensive.

| Role | Tier |
|---|---|
| Worker, plan text holds the complete code | cheapest (transcription plus testing) |
| Worker, 1-2 files with a complete spec | cheap |
| Worker, multi-file integration or prose spec | standard (floor for prose specs: cheap models take 2-3 times the turns) |
| Worker needing design judgment | strongest |
| Task reviewer | standard, scaled to diff size and risk |
| Scoped re-review of a small fix | cheap to standard |
| Fix rounds 4-5 worker | one tier above the worker that got stuck |
| Whole-branch review | strongest available |

Use the strongest tier only where judgment concentrates: the plan pre-review (if you run one) and the final risk pass. If a role is unavailable, continue with a substitute and label the report `degraded: <role>`.

### Per task
1. **Record BASE** (`git rev-parse HEAD`) before dispatching. Never use `HEAD~1` for a review range.
2. **Brief.** `bash scripts/task-brief PLAN_FILE N` writes the task's full text to a file and prints the path. Batch small same-shape edits (one change repeated across files) into one dispatch and review the diff as one unit.
3. **Dispatch the worker** with [references/worker-prompt.md](references/worker-prompt.md) (use the `scoped-task-worker` agent when installed, otherwise a general-purpose subagent). The dispatch holds: one line on where the task fits; the brief path ("read this first; exact values are in it"); interfaces and decisions from earlier tasks the brief cannot know; your resolution of any ambiguity; the report-file path (`task-N-brief.md` becomes `task-N-report.md`). Append `Task N: dispatched implementer (<agent id>)` to the ledger and record the agent identity. Do not paste earlier-task summaries into later dispatches.
4. **Handle the status.** `DONE`: review. `DONE_WITH_CONCERNS`: read the concerns; correctness or scope concerns are fixed before review, observations are noted. `NEEDS_CONTEXT`: supply it and re-dispatch. `BLOCKED`: add context and retry once, or use a stronger model, or split the task, or rule on a plan defect and re-dispatch carrying the ruling. Never retry unchanged.
5. **Review package.** `bash scripts/review-package PLAN_FILE BASE HEAD` prints the path of one file with commit list, stat and the diff with context. Dispatch the reviewer with [references/task-reviewer-prompt.md](references/task-reviewer-prompt.md): brief path, report path, diff path, and the plan's global constraints copied verbatim. Both verdicts are required: spec compliance and task quality. Never pre-judge ("do not flag X"), never ask it to re-run tests the worker already ran. Resolve every "cannot verify from diff" item yourself before closing the task; a confirmed gap is a failed spec review.
6. **Ledger and next.** Clean review: append `Task <N>: complete (commits <base7>..<head7>, review clean)` and mark the todo done. Minor findings go to the ledger as `Task <N>: minor (deferred): <one-liner>` and never enter the loop.

### Fix loop (spec fail, Critical or Important finding, or a confirmed gap)
A round is one fix dispatch plus one scoped re-review, at most five per task.
- A finding labeled plan-mandated, or one that conflicts with the plan text, is yours to rule on first: weigh it against the spec, ledger the ruling, then act.
- **Rounds 1-3:** resume the original worker with the open findings verbatim. If it cannot be resumed, dispatch a fresh one with brief, report path and findings; the report file is the persistent memory.
- **Rounds 4-5:** a fresh worker on a stronger model: "A prior implementer attempted this N times; you own it now. Read the report file."
- Each round the worker re-runs the covering tests and appends a fix report (tests, command, output). Dispatch the re-review only when all three are present.
- Re-review: `bash scripts/review-package PLAN_FILE FIX_BASE HEAD` (FIX_BASE is the head the last review saw) and [references/re-review-prompt.md](references/re-review-prompt.md). Verdicts per finding: ADDRESSED or NOT ADDRESSED, plus new breakage in the fix diff only. Out-of-scope observations become deferred minors.
- After each round: `Task <N>: fix round <R>/5 (<X> addressed, <Y> open: <one-liners>; commits <a7>..<b7>)`.
- **The breaker.** If round 5 still leaves findings open, stop dispatching and adjudicate each yourself. Reviewer wrong or contestable: park it with `Task <N>: parked | <finding> | Ruling: <why the code stands>`. Real but nothing builds on it: park it as real and deferred. Real and load-bearing (a later task builds on it, or it exposes a plan defect): rule on the smallest change that unblocks, ledger it, carry it into the next dispatch. Adjudicate only at the cap; every adjudication is a ledger line.
- Complete line after a tripped breaker: `Task <N>: complete (commits <base7>..<head7>, <K> parked)`.

Waiting on children: do local work meanwhile (ledger, reading reports); when idle, wait in bounded stretches of 5 to 10 minutes, post one line of status, and reconcile your live children. Never poll with short timeouts and never wait silently without bound.

## Final whole-branch review
Both modes. `bash scripts/review-package PLAN_FILE MERGE_BASE HEAD` (for example `git merge-base main HEAD`). Dispatch the deep tier with the `code-reviewer` agent (it pins `opus`) or the change-review method, give it the package path, plan and spec paths, the plan's review-focus section if any, and pointers to the ledger's `Ruling:`, parked and deferred-minor lines.

Optionally, just before it, launch dimension reviewers (tests, security, performance) in one message in parallel and feed their findings to the final reviewer.

Re-grade the findings by effect on a reasonable user, not by whether the spec names the input. Critical and Important enter exactly one fix pass: ONE fix dispatch with the complete list (never one fixer per finding), one scoped re-review of that fix wave, then adjudicate residuals as in the breaker. There is no second fix wave; residual load-bearing findings go to the user when the branch is finished. Minor findings go to the ledger and the final message.

## Finish
1. Plan close-out: run the plan's plan-level checks (Verification plan, Acceptance) and write each command and its output to the ledger. Then the process check (subagent mode): `bash scripts/ledger-audit PLAN_FILE`. Every completed task must have a dispatch line; exit 5 means the controller did the work itself, report it as a process violation. Inline mode: `--inline`.
2. Before deleting anything, collect every ledger line containing `Ruling:`, every parked finding and every deferred minor into your final message under "Rulings I made" and "Deferred minors" (use these two headings verbatim), in order, each ruling with what it costs if wrong. The lists are exhaustive; they are the only way those decisions reach the user. For rulings marked scope: architectural, propose ready ADR text in the same turn as the finish question; write `docs/adr/` only after the user says yes.
3. If the branch changed behavior, suggest requirements-spec change mode in the final message so the change is recorded as a delta against the living spec.
4. When the final review is clean and its fixes are committed, delete this plan's workspace directory only (sibling plans' directories are not yours). Use `trash` if available, never recursive force deletion.
5. Read `finish-branch` (`../../library/git-surum/finish-branch/SKILL.md`; a library method, not a Skill tool entry) and follow it from its step 1, with the branch step 1 forked from as the base. Its step-4 menu ends the final message: merge into `<base>` locally, push and open a PR, or keep the branch as is. A brief or plan that forbids merge or push does not skip the menu: keep is always one of its options, and the user picks. Merge and push run only on that answer.

## Verification
- Every task has a `Task <N>: complete` ledger line with commits and a clean or parked review (subagent mode) or a test command and output (inline).
- `ledger-audit` returns ok (subagent mode).
- The final review ran, its fix pass (if any) is committed with the suite green, and the final message contains the Rulings and Deferred minors lists and ends with the finish-branch menu (merge, PR, keep).

## Pitfalls
- Re-dispatching completed tasks after compaction: read the ledger first.
- Reading the whole plan into a worker: give it its brief file only.
- A worker or reviewer that spawns its own reviewer: a duplicate seat at full cost whose approval counts for nothing; flag it.
- Moving on with open Critical or Important findings that are neither fixed nor parked with a ruling.
- Adjudicating before the cap "to end the loop": that is pre-judging.
- Wiping untracked files in the repo destroys the git-ignored workspace; recover from `git log`.

## References
- [references/preflight.md](references/preflight.md): size tier, scan table, migration rule.
- [references/worker-prompt.md](references/worker-prompt.md), [references/task-reviewer-prompt.md](references/task-reviewer-prompt.md), [references/re-review-prompt.md](references/re-review-prompt.md): dispatch templates.
- [references/inline-mode.md](references/inline-mode.md): inline execution.
