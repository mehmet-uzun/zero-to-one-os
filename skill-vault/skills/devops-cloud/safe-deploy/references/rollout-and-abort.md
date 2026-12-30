# Staged rollout and abort criteria

## Ramp shapes

| Shape | Steps | Use when | Hold per step | Verification |
|---|---|---|---|---|
| Ring | 1 -> 5 -> 25 -> 50 -> 100% | payments, auth, data integrity, performance-sensitive paths | 24-72 h | full metric set at every step |
| Linear | equal daily steps | standard feature launch | 1 day | daily metric check |
| Log | fast early, slow tail: `pct(t) = target * ln(1+t) / ln(1+T)` | low-risk UI or copy change | short | start and end |
| Cohort | internal -> beta -> free -> paid -> all | value or risk differs per cohort | per cohort size | per-cohort metrics |
| Canary (deploy) | 1 -> 5 -> 10 -> 25 -> 50 -> 100% of traffic | new build, high risk | 15 min or more | canary vs stable side by side |

`scripts/rollout_planner.py --strategy <shape>` prints the schedule with dates (or minute offsets for canary), hold times, abort criteria and weekend notes.

Geo-staging can be layered on any shape: one low-traffic region first, then the rest, which surfaces locale, timezone and regional infrastructure problems before peak load.

## Abort criteria

Write them before the first step, as numbers against a measured baseline. Do not invent baselines: measure the current values first and put measured numbers in the plan.

| Signal | Abort when | Severity |
|---|---|---|
| 5xx rate | > baseline + 1 percentage point | high |
| 4xx rate (excluding expected 401/404) | > baseline + 5 percentage points | medium |
| p99 latency | > baseline x 1.2 | medium |
| p99.9 latency | > baseline x 1.5 | high |
| Conversion, retention or other business metric | < baseline x 0.95 | medium |
| Database CPU or other saturation | > 80% or saturation alert | high |
| SLO fast burn-rate alert | fires | high |
| Canary vs stable | 5xx difference > 0.1 pp or p99 difference > 10% | high |
| Metrics missing | no data for 2 evaluation intervals | stop (inconclusive is not a pass) |

Automate where possible: the alert sets the flag to 0% or routes traffic back to stable. Manual-only aborts get forgotten at 3 a.m.

## At every step

Before advancing, confirm:
1. health metrics inside the abort thresholds for the whole hold;
2. business metrics match or beat control;
3. no new error signatures in the logs (unique errors, not just totals);
4. no spike in support tickets for the affected feature;
5. the on-call engineer has seen no anomaly.

If any signal is off, hold. Never advance on schedule alone; the next step exposes many more users.

## Verification windows after reaching 100% (or after a plain deploy)

| When | What |
|---|---|
| first 5 minutes | active watch: health, error rate, logs, key flows |
| 15 minutes | confirm stable against baseline |
| 1 hour | final verification of latency and business metrics |
| next day | review daily metrics and tickets |

## Timing rules

- Hold time spent off-hours does not count toward the bake.
- No 100% on Friday afternoon; move it to Monday.
- Weekend or holiday steps need explicit owner approval and on-call coverage.
- Set a reminder for each next step with its abort criteria; "hold for a few hours" then forgetting is a common failure.

## Common mistakes

| Mistake | Fix |
|---|---|
| Skipping steps to finish faster | Aborts at 5% cost less than incidents at 100% |
| Advancing despite a small regression | Stop and investigate first |
| No verification defined per step | Define it before starting |
| Only manual abort | Wire threshold-based auto-abort |
| Comparing canary against last week | Compare against stable in the same window |
