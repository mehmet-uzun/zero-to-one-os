---
name: async-jobs-events
description: "Use when moving work out of the request cycle: background jobs, queues, workers, scheduled tasks, DLQ, transactional outbox, event publishing, sagas, CQRS, event sourcing, durable workflows. TR: arka plan işi, kuyruk, zamanlanmış görev, olay güdümlü mimari, saga."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Async jobs and events

Move work out of the request cycle safely and keep services consistent through events: jobs and scheduled tasks designed for at-least-once delivery, idempotent handlers, dead-letter handling, a transactional outbox instead of dual writes, the right delivery mechanism for each message, sagas with tested compensation, projections and event stores that survive replays, and durable workflows that stay deterministic. Default to synchronous; open an asynchronous lane only with a stated reason.

## When to use

- Sending email, webhooks, exports, reports, media processing or slow third-party calls in the background.
- Adding queues, workers, retries, timeouts, dead-letter queues or job status endpoints.
- Adding cron-style scheduled tasks.
- Publishing domain or integration events reliably (outbox) and consuming them idempotently.
- Coordinating a multi-service business transaction with a saga and compensations.
- Building CQRS read models and projections, an event store, or durable workflows on a workflow engine.

## When not to use

- Choosing the overall target architecture (monolith or services, whether to adopt CQRS at all): use the system design method.
- Retry, backoff, idempotency-key and circuit-breaker mechanics for a single call: use the backend resilience method (this method applies its rules to jobs).
- WebSocket or SSE fan-out to clients: use the realtime connections method.
- Analytics ETL or ELT pipelines: use the data pipeline method.
- Receiving third-party webhooks: use the external API integration method (its handler then enqueues work as described here).

## Steps

1. **Decide sync or async, in writing.** Keep request/response synchronous by default. Move work to the background when it is slow (more than about a second), unreliable (third-party), bursty (bulk) or naturally deferred (email, webhooks, exports). Do not make every interaction event-driven in a small team (as a rule of thumb, "event-driven across all services" with fewer than about 20 engineers is a stop sign); add event-driven integration when a second team or bounded context actually needs it. Use a durable workflow engine only for long-running, multi-step processes with waits, timers or human steps.
2. **Discover and reuse.** Find the existing queue backend, scheduler, broker, outbox table, job base class, retry defaults and monitoring. One queue system per service unless there is a measured reason.
3. **Define the job contract.** Payload is small JSON: entity IDs (never ORM objects or blobs), `tenant_id`, acting user ID, a stable idempotency key, correlation ID and a payload version. The API returns immediately with a job ID (`202 Accepted` plus a status URL) and persists job state `pending → running → succeeded | failed | dead`. Details: [references/jobs-workers.md](references/jobs-workers.md).
4. **Enqueue without dual writes.** Writing to the database and to a broker are two systems; a crash between them loses or invents work. Write the job or event to an outbox table in the same transaction as the state change and let a relay publish it. Never enqueue inside a transaction that may roll back, and never enqueue after commit without a recovery path. Details: [references/outbox-events.md](references/outbox-events.md).
5. **Assume at-least-once delivery; make every handler idempotent.** Use one of: a state guard (`UPDATE ... WHERE status = 'processing'`), a processed-messages table keyed by message ID in the same transaction as the side effect, or an idempotency key fixed in the payload and passed unchanged to external services. "Exactly once" is achieved by deduplication, not by the broker.
6. **Configure the worker explicitly.** Acknowledge after completion (late ack) with prefetch 1 for long jobs; ack or visibility timeout longer than the maximum job runtime; soft time limit for cleanup before the hard limit; per job: max attempts, exponential backoff with jitter, timeout; retry or discard by error class (transient retries, permanent goes straight to dead-letter); after the last attempt write to a dead-letter queue or table with payload, error and attempts, alert on it, and provide a replay command. Shut down gracefully: stop fetching, finish or release in-flight jobs. Separate queues by fairness class, route time-limited tasks only to pools that enforce time limits, measure queue wait and execution separately (execution starts at a single claim and is kept alive by a heartbeat lease), and test that routing matches settings, dev command, compose and deployment manifest (details in [references/jobs-workers.md](references/jobs-workers.md#queue-topology-workers-are-resource-profiles-queues-are-fairness-classes)).
7. **Run scheduled tasks once per slot.** The scheduler runs on exactly one node (or takes a leader lock); each run is keyed by its slot (`daily-digest:2026-10-01`) so a duplicate trigger is a no-op; schedules use UTC; long runs cannot overlap; decide the catch-up policy for missed runs.
8. **Choose the delivery mechanism per message.** Fire-and-forget pub/sub only for ephemeral signals (cache invalidation, presence). Anything that must not be lost goes to a durable stream with consumer groups, acknowledgements and replay, or to a work queue with a dead-letter queue. Events carry `event_id`, `type`, `version`, `occurred_at`, correlation and causation IDs and `tenant_id`; version them from day one; consumers tolerate duplicates and out-of-order delivery across keys.
9. **Coordinate cross-service work with a saga, not a distributed transaction.** Orchestration when you need visibility and central control, choreography for loose coupling of a few steps. Every step and every compensation is idempotent; compensations run in reverse order and must succeed even when the step's effect is absent; each step has its own timeout; saga state and outgoing commands commit together; replies for steps that are not executing are ignored; a stuck compensation goes to a dead-letter queue and pages; every saga ends with an outcome event. Details: [references/saga.md](references/saga.md).
10. **Add CQRS projections only when read needs diverge.** Define the acceptable lag; make projections idempotent by committing the checkpoint with the read-model write or by per-row version guards; never advance the checkpoint past a failed event; rebuild into a new table and switch. Details: [references/cqrs-projections.md](references/cqrs-projections.md).
11. **Event-source only where history is the requirement** (audit trails, temporal queries, complex domain workflows): append-only, optimistic concurrency per stream enforced by a unique constraint, versioned events, snapshots, readers that cannot skip late-committing events. Details: [references/event-store.md](references/event-store.md).
12. **Keep durable workflows deterministic.** Workflow code orchestrates and decides; all I/O, time-dependent and random work happens in idempotent activities with timeouts and explicit retry policies; test with a time-skipping environment and replay recorded histories before deploying changes. Details: [references/durable-workflows.md](references/durable-workflows.md).
13. **Carry tenant context.** The worker sets the tenant context from the payload before any query and fails the job without retry if it is missing.
14. **Make it observable.** Metrics: queue depth, age of the oldest message, job duration, retry and failure rate, dead-letter size, outbox backlog, projection lag, stuck sagas. Logs and traces carry the correlation ID from producer to consumer.

## Verification

Done means these tests or runs pass and their output is recorded:

- Handler unit tests run the job synchronously (eager or in-process mode): success path; transient error is retried; permanent error goes to the dead-letter store without retry; missing entity is a logged no-op.
- Duplicate delivery: the same message delivered twice produces one side effect; a second delivery with the same task ID cannot claim execution.
- Topology test: every queue has a consumer, routing matches settings, dev command, compose and deployment manifest, and no time-limited task is on a pool that cannot enforce limits.
- Crash: killing a worker mid-job leads to redelivery and a single completed effect.
- Outbox: a rolled-back transaction publishes nothing; a committed one publishes each event, and a relay re-run after a crash produces duplicates that consumers deduplicate.
- Scheduler: two scheduler instances (or two triggers for one slot) run the task once.
- Saga: failure injected at each step index runs compensations in reverse order and ends in `failed` with an outcome event; a duplicate step reply does not advance the saga twice; a timeout followed by a late success reply leaves a consistent state.
- Projection: replaying the same events twice leaves the read model unchanged; a full rebuild equals the incrementally built model.
- Workflow: time-skipping tests cover timers and retries; replay of recorded histories passes against the new code.
- Dashboards or alerts exist for oldest-message age and dead-letter size.

## Pitfalls

- **Enqueue before commit**: the worker runs before the row exists or after it was rolled back. **Enqueue after commit without an outbox**: a crash in between loses the job.
- **In-process queues** (arrays, threads, fire-and-forget promises) lose work on restart and do not scale across replicas.
- **Early acknowledgement** loses the job when the worker crashes; **visibility timeout shorter than the job** runs it twice concurrently.
- **Passing records instead of IDs**: stale data, serialization failures, oversized messages. Re-load by ID in the worker.
- **Retrying permanent failures** (validation, not found, declined) wastes capacity and floods logs; some engines retry forever unless told otherwise.
- **Time limit on the wrong pool**: a thread or greenlet pool silently ignores the hard limit; route time-limited tasks to process pools. **Duplicate task ID started twice**: claim once by task ID.
- **A dead-letter queue nobody watches** is silent data loss; alert on size and age, and keep a replay tool.
- **Holding database locks across external calls** inside a job; a crash after the external call but before the status update repeats the call unless an idempotency key is passed.
- **The scheduler on every replica** runs each cron task N times.
- **Pub/sub for important events**: offline subscribers miss them permanently.
- **Global ordering assumptions**: brokers order per partition or key at best; use per-entity versions to detect out-of-order events.
- **Projections that skip failed events** by advancing the checkpoint corrupt read models silently.
- **Position-based readers on a sequence column** can skip events whose transaction commits late; see the event store reference.
- **Non-deterministic workflow code** (system time, random numbers, direct I/O, threads) breaks replay.
- **Sagas without timeouts or outcome events** leave orders stuck forever in "pending".

## Requirements

- No dependency for the method itself. Optional: the project's message broker or job queue backend (a relational database with `FOR UPDATE SKIP LOCKED` works for modest throughput), and a durable workflow engine only for the durable-workflows reference.

## References

- [references/jobs-workers.md](references/jobs-workers.md): job contract, status table, worker settings, queue topology and queue-wait vs execution lease, retry and discard rules, dead-letter table and replay, idempotent handlers, scheduled tasks, fan-out, database-backed queue, testing, metrics.
- [references/outbox-events.md](references/outbox-events.md): dual-write problem, outbox table and relay, consumer inbox, event envelope and versioning, pub/sub vs durable stream vs work queue, ordering.
- [references/saga.md](references/saga.md): orchestration vs choreography, states, compensation rules, orchestrator and participant patterns, timeouts, stuck-saga detection, tests.
- [references/cqrs-projections.md](references/cqrs-projections.md): when CQRS pays off, consistency SLA, read-your-writes, idempotent projectors, rebuilds, lag monitoring.
- [references/event-store.md](references/event-store.md): requirements, schema, append with optimistic concurrency, safe global reading, snapshots, event versioning, backpressure.
- [references/durable-workflows.md](references/durable-workflows.md): workflow vs activity, determinism rules, activity timeouts and retries, patterns, versioning, time-skipping and replay tests, optional engine example.
