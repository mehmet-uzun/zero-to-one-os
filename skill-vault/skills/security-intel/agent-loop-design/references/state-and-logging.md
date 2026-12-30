# State, idempotency, logging, cadence and orchestration

Idempotency is only real if the loop can remember what it did between runs. Without state a loop double-acts, re-nags the same people and re-alerts the same issue.

## Where state lives

One state file and one append-only log per loop, in a directory the project owns (for example `.loops/<name>.json` and `.loops/<name>.log`). If the scheduler provides its own cursor or dedupe storage, use that; the point is durable state, not the file. Never keep state only in memory. Keep both out of version control unless they are meant to be reviewed.

## What to store

```json
{
  "loop": "example-watch",
  "last_run": "2026-01-01T09:00:00Z",
  "cursor": "2025-12-31T23:59:59Z",
  "handled": ["item_1042", "item_1077"],
  "cooldowns": {"item_1042": "2026-01-15T00:00:00Z"},
  "in_flight": ["change_v3"],
  "counters": {"item_1042_attempts": 2}
}
```

- cursor or watermark: the high-water mark of what was processed; only look past it.
- handled: dedupe keys of items already acted on.
- cooldowns: per-entity suppression windows.
- in_flight: open actions, so a conflicting one is not started.
- counters: attempt counts that drive stop conditions.

Prune expired entries. Never store raw personal data in state or logs; use ids or hashes.

## Idempotency patterns

- Watermark: process only items newer than the cursor, advance it only after a successful run.
- Dedupe set: check the key before acting, add it after.
- Cooldown map: check before contacting an entity, set after.
- In-flight guard: check before starting something that must not overlap.
- Query before mutate: if the change is already applied, skip.
- Atomic writes for state and output; a transaction for database writes.
- Assume the loop fires twice while the previous iteration is still running.

## Run logging

One line per run, whether or not it acted:

```
2026-01-01T09:00Z  checked=312  acted=2  note="2 items newly over threshold, staged"
2026-01-02T09:00Z  checked=298  acted=0  note="no action"
```

Use it to answer two questions. Is it a vanity loop (always `acted=0` and nobody misses it, or acting every run, which signals chasing noise)? Did it double-act (two runs on the same entity means dedupe or cooldown is broken)? On first run, set the watermark to "now" instead of processing all history; if a backfill is wanted, do a dry run first. When resetting, clear cursor and handled but keep cooldowns.

## Progress ledger (every N steps)

Answer each with a reason: is the request satisfied; is the loop repeating itself; is progress being made; what is the next instruction. Two "no progress" answers in a row switch to the stuck-recovery path.

## Cadence

Match cadence to how fast the signal actually changes.

| Signal speed | Cadence |
|---|---|
| Moves over weeks (rankings, long-term metrics) | Weekly |
| Moves over days (cost drift, creative fatigue) | Every 2 to 3 days |
| Funnel needing sample size | Weekly |
| Short intervention window (risk signals, incidents) | Daily or on trigger |
| Gradual decay | Monthly |
| Real-time events | Event trigger, not polling |

A weekly metric on 40 events per week measures noise. Over-frequent loops are the most common failure: they generate busywork, burn budget and train people to ignore the output.

## Orchestrating several loops

Layers: sensing (anomaly and tracking checks, a weekly review that routes), diagnostic watchers, action (mostly human-checkpointed), learning (an experiment backlog and postmortems that feed back). Rules:

- Data reliability first: a broken measurement layer makes every downstream loop act on lies.
- A weekly review acts as router and dispatches each notable mover to the loop that owns it.
- One owner per signal: one loop acts, the other only flags (never upsell an account that another loop marks as churning).
- Adopt one loop at a time, foundation before growth, and cap the total at what you can review. Retire loops nobody acts on. Re-audit quarterly.

## Gated actions

Two tiers: autonomous-safe (read, draft, stage, log) and gated (anything that sends, spends, publishes, deletes or touches personal data). Gated actions need a human checkpoint unless the user explicitly authorized autonomous action and set caps and an allowlist. Every such loop has a kill switch and an always-escalate list (large amounts, crisis communication, legal or privacy matters).
