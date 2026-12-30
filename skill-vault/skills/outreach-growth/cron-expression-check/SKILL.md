---
name: cron-expression-check
description: "Validate and explain one cron expression: field ranges, plain-English meaning, next run times, daily frequency, timezone, DST and day-of-month vs day-of-week pitfalls. TR: cron ifadesini doğrula, sonraki çalışma zamanı, saat dilimi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Cron expression check

Validate a single cron expression with a deterministic script instead of reasoning about it in your head. Models routinely get 0/1-based days, the day-of-month OR day-of-week rule and DST wrong.

## When to use

- Someone asks "when does `0 9 * * 1-5` run", "is this cron valid", "why did my job not run at 02:30".
- Before registering any schedule (crontab, CI schedule, scheduled task, workflow engine trigger, loop scheduler).
- Reviewing a schedule for frequency, clustering or DST risk.

## When not to use

- Designing the whole loop or choosing what to schedule: use the loop or scheduler design skill, then call this one for the expression.
- Cron dialects that need Quartz-only features (`L`, `W`, `#`, `?`, year field). The script reports them as unsupported instead of guessing.
- Inventorying existing jobs: use the automation auditor recipe.

## Requirements

`python3` 3.9 or newer (uses `zoneinfo`), standard library only, no network. On minimal systems the IANA database may be missing: `pip install tzdata`, or use `--timezone UTC`.

## Steps

1. Get the expression, the timezone the job actually runs in (IANA id such as `Europe/Berlin`; the host scheduler's zone, not the requester's), and the field layout (5 fields, or 6 with seconds first).
2. Run the checker:
   ```bash
   python3 scripts/cron_check.py --cron "0 9 * * 1-5" --timezone Europe/Berlin
   python3 scripts/cron_check.py --cron "*/15 0-6 * * 1-5" --count 5 --json
   python3 scripts/cron_check.py --cron "30 2 * * *" --timezone America/New_York --from 2026-03-07T00:00
   ```
   Use `--from` to inspect a specific period (for example around a DST change). Exit code 0 means valid, 1 invalid (the message names the field), 2 usage error.
3. Report: meaning in plain English, next N run times (local and UTC), runs per matching day and in the next 30 days, then every warning the script printed, each with the fix.
4. Compare the plain-English meaning with what the requester wanted. If they differ, propose a corrected expression and run the checker on it too.
5. If the schedule can be simpler, say so: `0 * * * *` is `@hourly`, `0 0 * * *` is `@daily`, `0 0 * * 0` is `@weekly`, `0 0 1 * *` is `@monthly`.

## Rules the script encodes (state them when relevant)

| Field | Range | Notes |
|---|---|---|
| second (optional, first) | 0-59 | Only in 6-field dialects (node-cron, Spring). Standard crontab has none. |
| minute | 0-59 | |
| hour | 0-23 | 24-hour clock |
| day-of-month | 1-31 | `0` is invalid |
| month | 1-12 or jan-dec | |
| day-of-week | 0-7 or sun-sat | 0 and 7 are both Sunday; ranges cannot wrap (`fri-mon` is invalid) |

- Syntax per field: `*`, `a`, `a-b`, `a,b,c`, `*/n`, `a-b/n`, `a/n` (from a to the maximum).
- Day matching (Vixie cron): if both day-of-month and day-of-week are restricted, a day matches when EITHER matches. If either field starts with `*`, both must match.
- DST uses wall-clock semantics: a local time that does not exist (spring forward) is skipped, a repeated local time (fall back) fires twice. Avoid 01:00-03:00 local in DST zones when exactly-once matters, or run the host in UTC.
- Standard cron and Claude Code session schedulers do not support `L`, `W`, `#`, `?`.

## Verification

- The script exited 0 and the next runs match what the requester expects (check the first 2-3 dates by hand).
- For DST-sensitive jobs, a run with `--from` set to the week before the transition was reviewed.
- Self-test passes: `python3 scripts/cron_check.py --selftest` prints `selftest: ok`.

## Pitfalls

- Evaluating in the wrong timezone: the host or runner zone decides, and many CI runners and servers are UTC.
- `0 0 13 * 5` is not "Friday the 13th"; it is every 13th and every Friday.
- `*/7` minutes does not stay 7 minutes apart: it runs at :56 then :00.
- Many jobs at `:00` or `:30` pile up; spread them across 5-minute slots with an off-peak minute such as :07.
- More than 100 runs per day usually means a missing field restriction, not intent.
- A job that is valid but never matches (`0 0 30 2 *`) passes syntax checks; the script flags "no run found".
