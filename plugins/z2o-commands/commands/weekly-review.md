---
description: "Evidence-based personal weekly review: open-loop scan, gated checklist, commitment health score, capacity-based week plan, regression check"
argument-hint: "[directory or notes to review] [--days N] [--history path]"
disable-model-invocation: true
---

# Weekly review

Run an evidence-based weekly review of the user's personal system. Scripts scan and gate; you and the user do the thinking. Never certify the review yourself: the gate issues the verdict and its exit code is relayed as is.

Arguments: `$ARGUMENTS`

All scripts live under `${CLAUDE_PLUGIN_ROOT}/scripts/weekly-review/` (python3, standard library only). Shell variables do not persist between commands, so write the full path in every call. If the variable is not expanded, glob `**/scripts/weekly-review/weekly_review_gate.py` under the plugin cache or the repository checkout. Calendar, notes and task connectors are optional; if none is connected, ask the user for the calendar and waiting-for facts instead of guessing.

## When to use / not to use

- Use: end of the work week, "run my weekly review", "too many open loops", a lapsed review habit (restart with a shorter pass, no guilt).
- Not for: dumping thoughts into actions (capture), reflecting on one conversation, or a team sprint retro. Not a mid-week "what is next" picker.

## Rules

- Scan before you ask: evidence from the scanner first; the user's memory is the thing not to trust.
- Steps 4 to 8 (the UPDATE phase) are mandatory. Skip one only with `--skip "N:reason"`; the gate still names it.
- Gate only what was proven. Run the gate with `--strict` and give each done step an `--evidence "N:what proves it"`. A done claim without evidence counts as unproven.
- Process, do not do: anything over two minutes becomes a next action, not a detour.
- Silence from other people is not completion. Chase, re-date or drop; never assume.
- Writes (task updates, calendar holds, archives, follow-up drafts) only after the user approves them; read every changed record back from its source.
- Timebox 60 to 90 minutes. Past two hours, gate what is done honestly, schedule the rest, stop.
- Do not invent problems. If there is no data (no history, no commitments file), say so and name the command that produces it.

## Steps

1. **Scope.** Directory to scan (argument, else ask), review window (default 7 days), the authoritative task or project store, calendars, allowed writes. Default is recommend and draft, not mutate. If two stores disagree, the user names the winner.
2. **Scan open loops.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/weekly-review/open_loop_scanner.py" --dir <dir> --stale-days 14` (add `--json` to post-process). It lists unchecked checkboxes, TODO and FIXME markers, and stale files. Route every loop to a list: next action, waiting-for, someday, or trash.
3. **CLEAR (steps 1 to 3).** Collect loose inputs; process every inbox to zero (clarify, do not do); mind sweep to capture what still rides in memory.
4. **UPDATE (steps 4 to 8, mandatory).**
   - 4: next-action lists: mark done, prune dead, surface stuck.
   - 5: previous calendar: missed or spawned commitments become actions.
   - 6: upcoming calendar: prepare, do not react.
   - 7: waiting-for list: chase, re-date or drop each item; a promise with no follow-up date is not tracked.
   - 8: every active project has exactly one next action.
5. **Coverage check.** Before moving on, confirm every active project and life or work area was addressed; name any that were not. Look for repeated themes (frequency), things that clustered in time, and contradictions between what the user says matters and where the time went. Surface them as questions, not verdicts.
6. **CREATE (steps 9 and 10).** Someday or maybe list: activate, keep, or kill. Capture new ideas while the head is clear.
7. **Audit commitments.** Build `commitments.json` as a list of `{"name", "days_since_touched", "has_next_action"}` from the real lists, then:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/weekly-review/commitment_auditor.py" --input commitments.json`
   It flags STALLED (over 14 days), NO-NEXT-ACTION, SOMEDAY-CANDIDATE (over 45 days) and prints the formula `100 - 30*stalled/total - 40*no_next/total - 30*someday/total` with the 0 to 100 score: HEALTHY (80 and above), DRIFTING (50 to 79), OVERCOMMITTED (below 50).
8. **Gate.** Show the checklist with `weekly_review_gate.py --list`, then:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/weekly-review/weekly_review_gate.py" --strict --done "1,2,3,4,5,6,7,8,10" --evidence "1:..." --evidence "2:..." --skip "9:reason"`
   Exit 0 is COMPLETE, 2 is INCOMPLETE (missing or unproven steps are named), 3 is bad input. Relay the verdict and every named gap unchanged. If INCOMPLETE, do the missing mandatory steps or schedule them, then re-run.
9. **Optional code activity** (only if the user works in a git repository): `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/weekly-review/code_activity.py" --repo . --days 7 --snapshot-dir <dir>`. It reports commits, active days, work sessions (45 minute gap), focus score, fix ratio (a ratio above 50 percent hints at a review gap), test line ratio, AI-assisted commits, per-author totals, and the delta against the last snapshot. With several contributors give each one praise anchored in a named commit and one growth area anchored in data; skip the team breakdown on a solo repo.
10. **Compare with last week.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/weekly-review/review_history.py" compare --history <history.jsonl> --score <n> --gate <COMPLETE|INCOMPLETE> --loops <n> --stalled <n> --no-next <n>`. A score drop of 5 or more, a gate that went COMPLETE to INCOMPLETE, or more stalled or actionless commitments is priority 0 and goes first in the plan. No history yet is fine: say so. Ask where the history file should live (suggest `<reviewed dir>/.weekly-review/history.jsonl`); then record this review with `review_history.py append` using the same flags plus `--verdict`.
11. **Capacity-based week plan.** Subtract fixed calendar load from available hours. Pick a small set of weekly outcomes plus near-term next actions, ranked by consequence, deadline, dependency and effort. Do not fill every free hour. Name explicitly what is deferred. Rank candidates with `review_history.py rank --input actions.json`, a list of `{"action", "impact", "ease"}` with impact and ease from 1 to 5 (score is impact times ease), and keep the top 3.
12. **Apply approved updates** and read them back. Report separately: done, drafts and proposals awaiting approval, blockers.

## Output

1. Verdict: gate result with named gaps, commitment score and verdict, regression flags.
2. Wins and completed commitments.
3. Overdue or at risk; stalled or ambiguous projects.
4. Waiting-for and follow-ups with dates.
5. Next week: outcomes, calendar constraints, what is deferred, the top 3 next actions.
6. Proposed updates awaiting approval; coverage gaps.

A fillable checklist is in `${CLAUDE_PLUGIN_ROOT}/scripts/weekly-review/assets/review_checklist.md`. Self-test the scripts with `--sample` (gate, auditor, scanner) and `--help`.

## Stop conditions

Gate COMPLETE, audit delivered, one first next action named: done. Timebox exceeded or the user says stop: gate the partial review honestly as INCOMPLETE, schedule the remainder, stop.
