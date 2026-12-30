# Schedule, leases and records

## schedule.json

```json
{"schema": 1, "routines": {
  "brief":      {"days": "daily",            "window": ["08:15", "12:00"], "key": "day",   "budget_min": 15},
  "ops-report": {"days": "mon,tue",          "window": ["09:15", "13:30"], "key": "week",  "budget_min": 30},
  "aso-report": {"days": "dom:1,dom:2,dom:3", "window": ["09:45", "14:00"], "key": "month", "budget_min": 40},
  "intake":     {"days": "first-weekday",    "window": ["12:45", "17:00"], "key": "month", "budget_min": 45, "first_run_exempt": true}
}}
```

| Field | Meaning |
|---|---|
| routine id | Lowercase letters, digits and dashes. Same string as the scheduled task name and the lease file name |
| `days` | Comma-separated tokens; any match allows the day |
| `window` | Local wall clock `HH:MM` start and end, inclusive. The only time the gate checks. No midnight crossing |
| `key` | Period key: `day` (local date), `week` (ISO week, `YYYY-Www`), `month` (`YYYY-MM`) |
| `budget_min` | Wall clock budget per period. A resumed run gets only what is left |
| `first_run_exempt` | Optional JSON boolean (`true`/`false`; a string such as `"false"` fails `check`). With no lease yet, skip the day and window checks once (an intake that must run the day it is installed) |

Day tokens: `daily`, `mon` to `sun`, `mon-fri`, `first-weekday` (weekday, day 1 to 7), `last-weekday` (weekday in the last seven days of the month), `dom:N` (day N of the month), `off`. `off` wins wherever it sits in the list: `mon-fri,off` never runs.

The fire time you register in the scheduler is not in this file and is not checked: a late fire inside the window works, a late fire outside it skips. Listing extra days (`mon,tue`, `dom:1,dom:2,dom:3`) gives a catch-up span: register the fire on every listed day; the period key still allows one completed run per week or month, so the extra fires skip as `skipped-already-ran`.

Clock rule: local wall clock only, never UTC and never a remembered time zone. Do not put a weekly routine on Sunday (the gate refuses it).

## Lease

`leases/<id>.json`, written only by the gate, atomically (exclusive `.lock` file, write to a temporary file, rename).

```json
{"schema": 1, "routine": "brief", "period": "2026-10-13", "token": "<hex>", "status": "in-progress",
 "started": 1792000000000, "deadline": 1792000900000, "spent_ms": 0, "budget_ms": 900000}
```

| Lease state when a fire arrives | Result |
|---|---|
| none | run, full budget |
| `in-progress`, deadline not reached | skip: another claim is active |
| any state, different period | run, full budget; a previous unfinished period is noted ("revalidate carried-over facts") |
| `completed`, same period | skip: period completed |
| `partial`, same period, budget left | run as a resume with the unused budget |
| `in-progress`, deadline passed, same period | skip: the run died; its whole budget counts as spent |
| unreadable or invalid | `failed`; the file is preserved for investigation |
| `.lock` older than 120 s | `failed`: orphaned lock; remove it by hand only after confirming no run is alive |
| `leases/` cannot be created or written | `failed`, with the OS error as the blocker (fix the permission or the sandbox allowlist) |

Only the token holder can `finish`. A resume keeps its existing progress and cursors; it never resets completed units and never extends the window.

## Verdicts and exit codes

| Verdict | Exit | Record written by the gate |
|---|---|---|
| `run` | 0 | no (the run writes it through `finish`) |
| `skipped-paused`, `skipped-out-of-window`, `skipped-already-ran` | 10 | yes |
| `failed` | 11 | yes, with the blocker |
| other error (root itself not writable) | 1 | no: the wrapper records it as an alert |
| bad usage | 2 | no |
| record refused | 3 | no |

`--now YYYY-MM-DDTHH:MM` is inspection only and requires `--no-record`; it never claims.

## Run record

`runlog.jsonl`, one JSON object per line:

```json
{"routine": "brief", "period": "2026-10-13", "start": "2026-10-13T08:31:02+03:00", "end": "2026-10-13T08:39:40+03:00",
 "status": "ok", "outputs": ["tasks/reports/131026-brief.md"], "blockers": [], "notes": "4 sources read"}
```

Statuses: `ok`, `partial`, `failed`, `skipped-paused`, `skipped-out-of-window`, `skipped-already-ran`, `blocked-login`, `blocked-input`. A run with nothing to do is `ok`, not a separate status. The record carries counts, paths and short notes. The gate refuses (exit 3) a field with more than one line, a secret-shaped string (API key, token, private key block, credential in a URL, a password literal) or an email address: the run log is the file most likely to be pasted somewhere. The check runs on the full text before the field is cut to its length cap, so a cut can never hide half a key or an address.

What the log answers: is a routine a vanity loop (always skipped, or acts every run and nobody misses it), did it double-act (two `ok` records in one period means something bypassed the gate), and how much of its budget a routine actually uses.
