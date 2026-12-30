# Report forms

## Daily report
```
# <Subject>: <date>
<2-3 sentence overview, written last>
## Completed      - <subject>: <what changed, result> (<source>)
## In progress    - <subject>: <status>
## Decisions
## Blockers and risks
## Next steps
```
Omit empty sections. Organize by workstream, deliverable or decision, not by source file, session or meeting. Each bullet names the subject, what changed and the supported result or status. If a requested date has no substantiated activity, write one scope-limited line: "No reportable activity established from <sources inspected>", never "no work occurred".

## Standup
```
# Update: <date>
## Yesterday   ## Today   ## Blockers   ## Topics for discussion
```
At most 15 bullets. Success criteria in "Today" ("finish API integration", not "work on API"). Link yesterday's report to the previous "Today" plan.

## 3P
```
<emoji> <Team> (<dates>)
Progress: <1-3 sentences>
Plans: <1-3 sentences>
Problems: <1-3 sentences>
```
Fixed format, matter-of-fact, with metrics where they exist. Audience has some but not full context.

## Waiting on (read from the tracking file; never reword or resolve items)
| # | Needs (decision, approval, credential, file) | Blocks | On answer |
|---|---|---|---|
- The item blocking the current phase is first and marked as such: it separates "progressing" from "stalled".
- An item with no Blocks value is still listed, flagged, with a note on whether it looks resolved-but-not-removed or never a real blocker.
- Nothing waiting: write "Waiting on: nothing" on one line, no empty table.
- Name which file you read as authoritative when two layouts exist (phase table vs checklist).
- No tracking at all: say so and list the paths tried; do not infer progress from git history.

## Blockers
Hard blocker: work completely stopped (missing access, failed CI, other team's unfinished work, missing decision). Soft blocker: work slowed (clarification pending but can proceed on assumptions, waiting on review while another task is available).
```
- [CRITICAL] <description>, blocked since <date>
  Impact: <what is stopped>
  Need: <specific action>   From: <person or team>
  Tried: <attempts>   If unresolved by <date>: <consequence>
- [NORMAL] <description>
  Need: <what unblocks>   Workaround: <if any>
```

## Stuck-work signals
- An item has stayed on the "today" list for 3 or more days.
- Consecutive commits attempting the same fix.
- A blocker that recurs across reports.
Report these as questions to the owner, not as conclusions.

## Commit summarization
Group by feature area or ticket, parse conventional-commit types, and turn them into outcomes: feat becomes "Implemented X for Y", fix becomes "Fixed Z affecting A", deploy becomes "Deployed B". Add the ticket title and status when referenced.
