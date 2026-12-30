# goal-loop-stop-hook

Keeps an in-session goal loop running with deterministic brakes. Script: `scripts/goal-loop-stop-hook.py` (Python 3 standard library, no network, fail-open, about 50 ms).

The hook is inert until the user starts a loop. It does nothing when no state file exists, when the state belongs to another session, or when `MASTER_GOAL_LOOP_OFF=1`.

## Use

```text
python3 "${CLAUDE_PLUGIN_ROOT}/profiles/ops/scripts/goal-loop-stop-hook.py" start "<prompt>" --gates GATES.md --max-iterations 20
python3 "${CLAUDE_PLUGIN_ROOT}/profiles/ops/scripts/goal-loop-stop-hook.py" status
python3 "${CLAUDE_PLUGIN_ROOT}/profiles/ops/scripts/goal-loop-stop-hook.py" cancel
python3 "${CLAUDE_PLUGIN_ROOT}/profiles/ops/scripts/goal-loop-stop-hook.py" --self-test
```

- `--gates FILE-or-DIR`: a gate ledger in the `acceptance-gates` format (`- [ ] G1: ...`, indented `CHECK:`/`EXPECT:`/`EVIDENCE:`, `ABANDON:` at column 1). A directory means `*.md` and `gates/*.md` inside it. The loop is complete only when every gate is met. A checked runnable gate with empty or `pending` evidence counts as unmet. Abandoned gates end the loop as a handoff, never as success. The ledger is only read; no `CHECK:` line is executed here.
- `--completion-promise TEXT`: used when no ledger exists. The last assistant message must contain `<promise>TEXT</promise>`. The promise is the model's own statement, so prefer a ledger.
- `--max-iterations N`: 1 to 1000, default 20.
- State: `<project>/.claude/goal-loop.local.md` (plus a small `.recent.json` sidecar). Add `.claude/goal-loop.local*` to the ignore file.

## Brakes

| Brake | Behavior |
|---|---|
| Iteration cap | Reached: state removed, stop allowed, notice says it is not a success |
| No gate progress | 6 consecutive blocks with an unchanged resolved gate state: loop released with a notice |
| Corrupt state | Non-numeric counters, missing prompt or rule: state removed, stop allowed |
| Session isolation | Another session's state is ignored |
| Host limit | Claude Code ends the turn itself after 8 consecutive blocks |
| Repetition | PostToolUse: the same tool and arguments 3 times in the last 8 calls injects a reminder to fill the progress ledger and to escalate on a repeated error or budget overrun |

Text returned to the host is stripped of control and bidirectional characters and capped.

## Command templates (user-invoked only)

Put these in `plugins/commands/commands/` if wanted. Both must carry `disable-model-invocation: true` so the model cannot start or cancel a loop on its own, and a narrow `allowed-tools`.

```markdown
---
description: Start a goal loop that blocks Stop until the gate ledger is met
argument-hint: PROMPT [--gates FILE] [--max-iterations N] [--completion-promise TEXT]
disable-model-invocation: true
allowed-tools: Bash(python3 *goal-loop-stop-hook.py start:*)
---
Run `python3 "${CLAUDE_PLUGIN_ROOT}/profiles/ops/scripts/goal-loop-stop-hook.py" start $ARGUMENTS`, then work on the task. When you try to stop, the same prompt is fed back. If a completion promise is set, output it only when it is completely true; never write it to escape the loop.
```

```markdown
---
description: Cancel the active goal loop
disable-model-invocation: true
allowed-tools: Bash(python3 *goal-loop-stop-hook.py cancel:*)
---
Run `python3 "${CLAUDE_PLUGIN_ROOT}/profiles/ops/scripts/goal-loop-stop-hook.py" cancel` and report the iteration it was at.
```

## Notes

- Design decisions (is this a loop, what is the goal check, what is the cap) live in `agent-loop-design`; writing the gates lives in `acceptance-gates`. Dispatch waves and leases are not read here; `gate-check --scope` reports those.
- Other Stop hooks in this package (`debug-leftover-guard`, `prose-lint-hook`) still run on every Stop. If a dispatcher plugin owns Stop handling, load this file with `importlib` and call `evaluate(payload)` instead of registering `hook.json`.
- Language: Python instead of Node, following the hook script convention of this repo (`scripts/<name>.py`), so the hook needs no extra runtime.
