# SLI and SLO design

## Terms

| Term | What | Audience |
|---|---|---|
| SLI | measurable signal of user-perceived health, as a ratio of good events to valid events | engineering |
| SLO | target for the SLI over a window (e.g. 99.9% over 28 days) | engineering, product |
| Error budget | 1 - SLO: how much "bad" the window may contain | engineering, product |
| SLA | customer-facing commitment with penalties | customers, legal |

Keep SLAs out of SLO documents. The SLA must be looser than the SLO (SLA 99.9% means SLO around 99.95%) so engineering reacts before customers are owed anything.

## The user test

Before accepting a signal as an SLI, ask: when it turns bad, does a user notice?

| Signal | User notices? | SLI? |
|---|---|---|
| HTTP 5xx ratio at the edge | yes | yes |
| p99 latency at the load balancer | yes | yes |
| successful login ratio | yes | yes |
| backend CPU or memory | no | no (capacity signal) |
| pod restarts | not until too late | no |
| database query time | indirectly | only if it dominates user latency |

## Five SLI types

| Type | Good / valid | Use when |
|---|---|---|
| request success | requests without 5xx, timeouts, protocol errors / all valid requests | request-driven services |
| request latency | requests faster than a threshold / all valid requests | speed is part of the experience (most user-facing services) |
| availability time | window minus downtime / window | always-on systems without a request unit (control planes, DNS) |
| data freshness | records younger than a threshold at read time / all records read | dashboards, search indexes, feeds |
| correctness | outputs verified correct / outputs verified | ranking, fraud scoring, ML; needs ground truth |

Edge cases to decide explicitly:
- 4xx are usually client errors and not bad; 429 is bad (we refused), 401/403 are bad if caused by us.
- A success after 30 seconds is a failure for users: pair success with a latency SLI.
- Cancelled requests: define whether they count.
- Latency threshold: from 30 days of data, near the p95 of normal operation; it must be an existing histogram bucket bound.
- Availability: define "down" (how many consecutive failed probes, from where, per region or global).

Write every SLI as four facts: what is counted, what "good" means, what is excluded (health checks, bots, synthetic and internal traffic), and where it is measured (load balancer, service edge, client). Example:

```
good:  sum(rate(http_requests_total{job="checkout",route!="/healthz",code!~"5.."}[5m]))
valid: sum(rate(http_requests_total{job="checkout",route!="/healthz"}[5m]))
```
Express SLIs so that higher is better (good / valid), matching the target.

Separate SLIs for journeys with different criticality (checkout vs browse); an average over "the API" hides the one that matters.

## Choosing the target

1. Measure the SLI per day for the last 30 days (at least).
2. Start at a target the system already met on most days, rounded down to a common step (99.95, 99.9, 99.5, 99): `slo_designer.py --measured <30d value>` warns when the target is above it and suggests one.
3. Tighten later; loosening after announcing a target costs credibility.

Never copy 99.9% onto every endpoint. Reality check:

| Service | Typical target |
|---|---|
| internal tool, occasional use | 99% |
| standard customer-facing app | 99.9% |
| commerce, payments | 99.95% |
| critical infrastructure | 99.99% (needs multi-region failover and a team to run it) |

## Choosing the window

| Window | Use | Trade-off |
|---|---|---|
| 7 days | fast-changing systems | noisy |
| 28 days (default) | most services; whole weeks, no month-length skew | balanced |
| 30 days | aligned with monthly reporting | slightly uneven weekday mix |
| 90 days | contract reporting | too slow for engineering decisions |

## Ownership, review, scope

- Exactly one owning team per SLO: keeps the SLI correct, routes alerts, runs the review, writes the postmortem when it is violated.
- Review quarterly at least (monthly for systems under active development): too easy (never burned) means tighten; too hard (often burned) means loosen or invest; alerts too noisy or too late means adjust.
- Revisit the SLI when the system changes: new failure modes (a circuit breaker that returns 5xx), sync-to-async moves, new endpoints.
- Do not define an SLO for experiments that may be removed within a month, for systems where user experience cannot be measured yet, or as reporting theater nobody acts on.

## Common mistakes

- Target too high: every blip violates the SLO and alerts become noise.
- Wrong SLI: CPU as a proxy, so dashboards are green while users suffer.
- No error budget policy: burning budget changes nothing.
- Single-window alerting: either pages on every spike or notices exhaustion after the fact.
- Counting bot, synthetic or internal traffic in the denominator.
- Stale SLI definitions that no longer match the system.
