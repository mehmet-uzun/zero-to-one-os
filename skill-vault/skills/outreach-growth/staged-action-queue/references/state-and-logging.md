# State and run logging

Idempotency needs memory between runs, otherwise a scheduled automation double-acts, re-nags the same people or re-alerts the same issue. Keep state durable (a file or the scheduler's own cursor storage), never only in memory.

```
.agents/state/<automation>.json    the automation's memory
.agents/state/<automation>.log     append-only run log
```

```json
{
  "automation": "churn-signal",
  "last_run": "2026-07-01T09:00:00Z",
  "cursor": "2026-06-30T23:59:59Z",
  "handled": ["acct_1042", "acct_1077"],
  "cooldowns": {"acct_1042": "2026-07-15T00:00:00Z"},
  "in_flight": ["exp_pricing_v3"],
  "counters": {"acct_1042_attempts": 2}
}
```

| Field | Use |
|---|---|
| cursor | high-water mark; process only newer items; advance at the end of a successful run |
| handled | dedupe keys already acted on; check before acting, add after |
| cooldowns | entity to next-eligible timestamp; no second action inside the window |
| in_flight | open actions or tests; do not start a conflicting one |
| counters | attempt counts that drive stop conditions (for example stop after 2 follow-ups) |

Prune expired `handled` and `cooldowns` entries. Never put raw personal data in state or logs: use internal IDs or hashes.

## Run log

One line per run, whether or not it acted:

```
2026-07-01T09:00Z  checked=312  acted=2  note="2 accounts newly at risk, packets staged"
2026-07-02T09:00Z  checked=298  acted=0  note="no action"
```

Questions the log answers: is it a vanity loop (acts never, or every single run, and nobody misses it), and did it double-act (two runs on the same entity means dedupe or cooldown is broken).

## Reset and backfill

- Reset by clearing `cursor` and `handled`, but keep `cooldowns` so a reset does not re-contact recent recipients.
- First run with no state: set the cursor to now. For a real backfill, do a dry run first (log what it would do, act on nothing) and respect cooldowns.
