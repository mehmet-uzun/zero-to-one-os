---
name: time-block-planner
description: "Plan today as time blocks: classify deep vs shallow work, enforce a shallow-work budget, protect 90-minute focus blocks, log focus sessions and streaks, run a shutdown ritual. Günü planla, zaman bloğu, derin iş, odak saati."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Time-block planner

Turn a raw task list into a day where attention is the protected resource: deep tasks take the earliest hours in blocks of at least 90 minutes, shallow work is batched into at most two windows, buffers absorb attention residue, and the schedule refuses more than 4 hours of deep demand. A local ledger of focus sessions keeps the weekly deep-hours target measured, not felt. The scripts do the arithmetic; you keep the judgment.

Bundled files (`scripts/...`, `references/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run scripts with that directory as prefix, for example `python3 <this directory>/scripts/time_block_planner.py --help`.

## When to use

- Planning a day or the rest of a day from a task list ("plan my day", "time-block", "günü planla").
- Checking whether the shallow share of a task list fits a budget before scheduling.
- Protecting focus hours, logging focus sessions, checking weekly deep hours and streak.
- Closing the day with a shutdown ritual.

## When not to use

- Deciding WHAT matters today (pick the tasks first; this skill plans WHEN and HOW).
- Managing the task list itself, due dates, recurring items: use `personal-task-manager`.
- Team capacity or sprint planning (this is one person's attention).
- Scheduling meetings with other people: use `channel-digest-search` (meeting time search) or the calendar tool.

## Requirements

Python 3 standard library only. No network, no paid service. The session ledger defaults to `$XDG_DATA_HOME/time-block-planner/sessions.json` (`~/.local/share/...` when unset); override with `--state PATH` or the `TIME_BLOCK_STATE` environment variable.

## Steps

1. **Collect.** Get today's tasks with rough minutes each (or from `$ARGUMENTS`), the day's hard start and hard end, and an optional lunch time. If the task list lives in `personal-task-manager`, read it from there.
2. **Classify and budget the shallow work.** The auditor classifies each task deep vs shallow by keywords (an explicit `:deep` or `:shallow` suffix always wins; unclassified counts as shallow), computes the shallow share against the budget, and prints the forcing question per shallow item.
   ```bash
   python3 scripts/shallow_work_auditor.py \
     --task "Write investor update:60" --task "Email triage:45" \
     --task "Analyze churn cohort:90:deep" --budget 50
   ```
   `OVER-BUDGET` (exit 2): cut, batch, or delegate before building any schedule. Settle borderline items with the forcing question below, not with the keyword guess.
3. **Block the day.** Feed the surviving tasks, with explicit modes, to the planner.
   ```bash
   python3 scripts/time_block_planner.py --start 08:30 --end 17:00 --lunch 12:30 \
     --task "Write product spec:120:deep" --task "Email sweep:30:shallow"
   ```
   Output is gap-free from start to end: deep blocks first, 10-minute buffers, shallow in two batches (after the deep blocks and at end of day), named flex blocks for slack. Two refusals, both exit 2: deep demand past 240 minutes (it names what to defer) and shallow overflow past `--end` (it names what to drop). Never extend the day; defer by name.
4. **Log sessions.** After each real focus block:
   ```bash
   python3 scripts/focus_session_logger.py log --minutes 90 --label "Write product spec"
   python3 scripts/focus_session_logger.py status --target 15
   python3 scripts/focus_session_logger.py streak
   ```
5. **Revise when the day breaks.** Re-run the planner with the surviving tasks and the current time as `--start`; same rules, shorter day. A broken block means redraw the rest, not abandon the plan.
6. **Shutdown ritual.** At the hard stop run `assets/shutdown_checklist.md`: capture every open loop, give each a when, glance at tomorrow, bank the sessions, say the closing phrase.

### Thresholds (encoded in the scripts)

| Rule | Value |
|---|---|
| Shortest deep block (shorter tasks are widened) | 90 min |
| Deep ceiling per day (refused above, exit 2) | 240 min |
| Buffer between work blocks | 10 min |
| Shallow windows | at most 2 |
| Lunch | fixed 30 min, blocks never straddle it |
| Shallow budget default | 50% (the usual band is 30-50%) |
| Weekly deep-hours target default | 15 h |

Forcing question for shallow items: how long would it take to train a smart recent graduate to do this? Days or weeks means shallow (batch it, delegate it, say no); months means probably deep.

## Verification

- Auditor and planner exit 0, or exit 2 with the named cut list acted on (task list changed, then re-run to exit 0).
- The plan has no gaps and no block past the hard end; deep total at or below 4 h.
- `focus_session_logger.py status` shows the logged minutes after a `log`.
- Quick self-test of the scripts: `python3 scripts/time_block_planner.py --sample` (exit 0) and `python3 scripts/shallow_work_auditor.py --sample` (exit 0).

## Pitfalls

- Calling shallow work deep to dodge the budget; use the forcing question.
- Scheduling more than 4 deep hours "just this once": the planner refuses because depth past the ceiling is fake depth.
- Sprinkling shallow tasks between deep blocks; each one costs a refocus.
- Letting the evening absorb overflow; the end time does not move.
- Skipping the shutdown ritual; open loops steal tomorrow's first block.
- Shell quoting: task specs are `name:minutes[:mode]`, so a task name containing a colon breaks parsing (use a dash).

## References

- [references/deep-work-basics.md](references/deep-work-basics.md): deep vs shallow, the 4-hour ceiling, attention residue, why deep blocks go first.
- [references/time-blocking-method.md](references/time-blocking-method.md): plan every minute, block sizes, buffers, revising without guilt, fixed end time.
- [references/shallow-work-budget.md](references/shallow-work-budget.md): the 30-50% band, saying no, batching, the shutdown ritual.
- [assets/example_time_block_plan.md](assets/example_time_block_plan.md): a full worked day (audit, plan, mid-day revision, shutdown).
- [assets/shutdown_checklist.md](assets/shutdown_checklist.md): end-of-day ritual template.
