# Mechanisms

Choosing how a loop runs is separate from deciding whether it should exist. Decide the design first (SKILL.md Steps 0 to 6), then pick one mechanism here.

## Consent and scope

Autonomous operation must be explicitly requested and scoped by the user. Do not create schedules, dispatch remote agents, write persistent memory, use computer control, post externally, modify third-party resources or act on private communications unless the user approved that capability and the target workspace. Prefer a dry-run plan and a local queue file before enabling anything recurring or event-driven. Keep credentials and private data out of loop prompts, state files and logs.

## Pick the trigger

| Trigger | Use when |
|---|---|
| Fixed schedule | The task is tied to the clock (daily brief, Friday review) |
| Dynamic wake-up | The task should react to state, not the clock; sleeps longer when idle |
| Until a condition | Check until something becomes true, then stop; always bounded |
| External event | Something pushes: a webhook, a file change, a log line |

Over-frequent cron wastes tokens when the work is not ready; self-paced wake-ups scale down when idle. When unsure whether to run for a week or a month, start with a week and extend after seeing it work.

## Mechanism table

| Mechanism | Lives | Survives session end | Good for |
|---|---|---|---|
| In-session Stop hook (`goal-loop-stop-hook`) | The session | No | Same prompt repeated until a goal ledger or completion promise is met |
| Session scheduler (the built-in `/loop`, `CronCreate`) | The session | No | Polling and recurring prompts while the session is open |
| Event monitor (the `Monitor` tool) | The session | No | One notification per matching event; filter must cover failure states, not only success |
| External scheduler (OS cron, CI schedule) running a headless CLI | The machine or CI | Yes | Work that must run with no session open |
| Workflow script | A workflow run | Per run | Fixed multi-step parallel jobs with a barrier |
| Headless CLI wrapper script | A shell | Per run | Bounded retry around one agent call with an outside checker |

Facts to state to the user when scheduling in a session: jobs created by the session scheduler live only in that session, recurring ones auto-expire after about 7 days, and they fire only while the session is idle. Avoid the :00 and :30 minute marks unless the user needs that exact time. Record the job id returned so the loop can be deleted; a loop with no recorded way to stop is orphaned.

For anything that must survive a closed session, configure an external scheduler explicitly (schedule, working directory, allowed actions, authentication). Asking an agent to "schedule" something does not provision an always-on scheduler.

## When the same-prompt in-session loop fits

Good: net-positive success criteria that a command can check, work that benefits from iterating on its own previous output in the files and history, greenfield tasks with tests. Not good: tasks needing human judgment or design decisions, one-shot operations, unclear success criteria, debugging a live production incident.

Rules for a completion promise: the model may output it only when the statement is completely true; it never lies to escape the loop. Treat the promise as the secondary signal. The primary signal is an external check (a gate ledger) that the model cannot write. Always set a turn cap.

## Dynamic wake-up delays

Per the original guidance (verify against the current scheduler documentation before relying on it; this could not be checked at build time because the wake-up tool was not available):

| Delay | Use |
|---|---|
| 60 to 270 seconds | Active work where state is about to change; stays inside the model's short prompt cache |
| exactly 300 seconds | Avoid: pays a cache miss without amortizing it |
| 300 to 3600 seconds | Waiting on something that takes minutes to change |
| 1200 to 1800 seconds | Idle ticks with no specific signal |

## Headless wrapper with three named brakes

```bash
#!/usr/bin/env bash
# goal-loop.sh: run a headless agent until the goal test passes or attempts run out.
set -u
MAX_ATTEMPTS=5
for i in $(seq 1 "$MAX_ATTEMPTS"); do
  FEEDBACK=$(./goal-test.sh 2>&1) && { echo "done in $i attempt(s)"; exit 0; }
  claude -p "Goal: <the goal>. The goal test currently fails with:
$FEEDBACK
Fix the code so the goal test passes." \
    --permission-mode acceptEdits --output-format json --max-turns 20 > ".attempt-$i.json"
done
echo "goal test still failing after $MAX_ATTEMPTS attempts: handing back to a human"
exit 1
```

The three brakes stay visible and named: the checker outside the model (`goal-test.sh`), the stop rule (the test passes), the budget (`MAX_ATTEMPTS`, plus a cost cap read from the JSON output). The checker output goes back verbatim as the next prompt. Adapt the agent command to the CLI in use.

Use the JSON result for spend and failure detection: the session id (for resuming), the turn count, the total cost and the result subtype (success versus error subtypes such as max-turns or budget) are in the single result object printed by `--output-format json`. Do not approve permission dialogs you have not read; in a headless run prefer a narrow permission mode in a throwaway worktree over bypassing permissions.

## Sequential pipeline pattern

A scripted sequence of fresh-context calls (implement, cleanup, verify, commit) gives isolation per step and propagates exit codes. Principles:

1. Each step is isolated: a fresh context per call, state passes through files, not prompt length.
2. Order matters: each step builds on the filesystem state the previous one left.
3. Replace negative instructions ("do not test types") with a separate cleanup pass that removes the unwanted output; two focused agents beat one constrained agent.
4. Bridge iterations with a shared notes file (progress, next steps) that the agent reads at the start and updates at the end.
5. Do not retry the same failure: capture the error context and feed it to the next attempt.
6. The reviewer is never the author. If parallel agents may touch the same file, you need a landing strategy (sequential landing, rebase, conflict context fed back).

Anti-patterns: infinite loops without a max-runs, max-cost, max-duration or completion-signal exit; no context bridge between iterations; all agents in one context window; ignoring file overlap in parallel work.

## Memory and queue

Keep the loop's queue and memory small: a plain file listing active and completed tasks is enough. Archive old entries instead of letting the file grow. Always verify that scheduled runs completed, and give every scheduled prompt an error path (stale data is reported as stale, never as movement).

Memory servers and other integrations are optional. Pin an exact package and version after reviewing the publisher; never register a guessed or unpublished package name, because installing by name executes whatever is later published under it.

## Parallel and orchestrated loops

Fan-out, merge queues and worktree isolation belong to `parallel-agent-dispatch` and `git-worktree`. For multi-unit work: decompose into units with dependencies and acceptance criteria, run units in dependency layers, give every unit tier-driven depth (trivial units skip research and review), and land through a merge queue where an evicted unit re-enters with its conflict context.
