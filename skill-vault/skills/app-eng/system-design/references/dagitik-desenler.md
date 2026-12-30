# Distributed patterns

Event-driven design, schema evolution, saga, CQRS, service decomposition, resilience and team topology. Read the gating questions in the main skill first: each pattern here needs a measured reason.

## Event design standards

- Events are immutable facts in the past tense (`OrderPlaced`, `PaymentReceived`). Corrections are new compensating events, never edits.
- Standard envelope on every event: `eventId`, `eventType`, `aggregateId`, `timestamp`, `version`, `correlationId`, `causationId`. `correlationId` traces a chain back to the originating command; `causationId` names the direct parent.
- Keep events small: what changed, not the whole aggregate. Consumers query for extra context.
- Distinguish domain events (business-meaningful state changes inside a context) from integration events (cross-service notifications with a stable public schema).
- Define schemas in JSON Schema, Avro or Protobuf; register them and validate on publish.
- Topics follow business domains (`orders.events`), not technical concerns (`database.changes`).

## Schema evolution, snapshots, replay

1. Version events explicitly. When a schema changes, write an upcaster that transforms old events to the new shape during replay; never rewrite stored events.
2. Snapshot an aggregate every N events (typically 100 to 500) to bound replay time.
3. Projections must be idempotent: the same event delivered twice yields the same result.
4. Replay must be safe: rebuild projections from a full event replay in a test and compare with the live read model.
5. Archive old events to cold storage once active replay no longer needs them.

## Queues and delivery

Choose by guarantee: ordered durable streams (log-based brokers), flexible routing (exchange-based brokers), managed simplicity (cloud queues), low-latency pub/sub (lightweight brokers). Compare on ordering, durability, replay, throughput and operational cost, not brand.

- Consumer groups scale horizontally; one consumer per partition.
- Dead-letter queue after a configured retry count; monitor DLQ depth and have a recovery worker.
- Message TTL from business requirements; unconsumed expired events signal a health problem.
- Monitor consumer lag (latest published minus latest consumed per group) and alert on growth.

## Saga

Use when a business transaction spans services and two-phase commit is unavailable.

- Orchestration (central coordinator, explicit state machine) or choreography (services react to each other's events). Orchestration for more than three steps or when you need to see the whole flow.
- Every step has an action command and a compensation command. Compensations are idempotent and always report a result, even when the original effect was already undone.
- Per-step timeouts, never a single global timeout; each step has its own latency profile.
- Persist saga state durably (a `saga_log`); a coordinator restart resumes from the last known state.
- Propagate `saga_id` through every event and log line; log `saga_id, step, old_state to new_state`.
- Compensate in strict reverse order of execution.
- Guard each step with an idempotency key so a restart does not execute it twice.

Troubleshooting:

| Symptom | Cause | Fix |
|---|---|---|
| Stuck in COMPENSATING | A compensation handler throws and never publishes its result event | Every compensation publishes a completion event even when the target was already rolled back (treat "not found" as success); add DLQ handling to compensation consumers |
| Duplicate execution after restart | Replayed events re-run completed steps | Idempotency key per step; check before executing |
| Choreography loses events | Downstream service offline when published | Durable replicated broker plus a saga state table to replay from the last good step |
| Spurious compensation on slow steps | One global timeout shorter than a valid slow step | Per-step timeouts configured by step type |
| Data inconsistent after rollback | Compensation order differs from execution order | Iterate from the current step minus one down to zero; test by failing at each step index |

Test: inject a failure at every step index in an integration test and assert the final state, the compensation order and the emitted events. Stop only when each compensation path has been exercised.

## CQRS

- Separate the write model (commands, validated in handlers before any state change) from the read model (queries, denormalized for the access pattern). One event stream may feed several projections.
- Accept eventual consistency and define the acceptable lag as an explicit SLA (for example "read model within 2 seconds at p99"). Design the UI for the propagation delay.
- Do not query inside commands; do not couple the read and write schemas; version events.
- Start simple: a database view or an index often removes the need for a separate read store.

## Service decomposition

Strategies: by business capability, by subdomain (bounded context), strangler for gradual extraction.

- Database per service; no shared databases. Services communicate through contracts only.
- Hybrid communication: synchronous calls where the caller needs the answer now, asynchronous events for workflows that can finish later.
- Extraction order: lowest coupling and highest independent value first; each extraction has a rollback plan and a success metric.
- Team topology: system structure follows team structure (Conway). If one team owns several services, they may be containers of one system; if separate teams own them, model them as separate systems. A service nobody owns end to end is a liability.
- Preconditions for microservices: enough teams to need independence, a platform team, bounded contexts that rarely share transactions, operational maturity (tracing, on-call, automated deploys).

## Resilience patterns

| Pattern | Use | Note |
|---|---|---|
| Timeout on every remote call | Always | Shorter than the caller's own deadline |
| Retry with exponential backoff and jitter | Transient faults, idempotent operations only | Cap attempts; retries multiply load |
| Circuit breaker | Repeated downstream failure | Fail fast; half-open probing |
| Bulkhead | Isolate pools per dependency or tenant | Limits blast radius |
| Rate limiting and backpressure | Protect shared resources | Apply before queues grow unbounded |
| Fallback or degraded mode | Non-critical dependencies | Decide the degraded behavior in advance |
| Health checks and graceful shutdown | Orchestrated environments | Separate liveness from readiness |

Chaos tests (kill a dependency, inject latency) verify these claims in a staging environment; mark untested resilience as "not verified".

## Operational readiness

Distributed tracing with correlation ids, metrics aggregation, centralized logs, SLIs and SLOs per service, runbooks, load test before launch, disaster-recovery exercise, security scan, deployment with canary and automated rollback.
