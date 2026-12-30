# Background jobs and workers

## Job contract

| Field | Rule |
|---|---|
| `job_type` | Stable name (`invoices.export`), not a code path |
| Payload | Small JSON: IDs only, re-loaded by the worker |
| `tenant_id`, `actor_id` | Always present in multi-tenant systems |
| `idempotency_key` | Fixed when the job is created; passed unchanged to external calls |
| `correlation_id` | Copied from the originating request for tracing |
| `payload_version` | Bump on incompatible payload changes; workers accept old and new during rollout |

Serialize with JSON only; never accept pickled or language-native serialized payloads (code execution risk and version coupling).

## Return immediately, persist state

```sql
CREATE TABLE jobs (
  id            uuid PRIMARY KEY,
  tenant_id     uuid NOT NULL,
  job_type      text NOT NULL,
  status        text NOT NULL CHECK (status IN ('pending', 'running', 'succeeded', 'failed', 'dead')),
  attempts      int  NOT NULL DEFAULT 0,
  run_at        timestamptz NOT NULL DEFAULT now(),   -- delays and backoff
  result        jsonb,
  error_code    text,
  created_at    timestamptz NOT NULL DEFAULT now(),
  started_at    timestamptz,
  completed_at  timestamptz
);
```

```text
POST /exports            -> insert job (pending) + outbox row in one transaction
                         -> 202 Accepted, Location: /jobs/{id}, body {job_id, status: "pending"}
GET  /jobs/{id}          -> {status, created_at, started_at, completed_at,
                             result (only if succeeded), error_code (only if failed), is_terminal}
```

The status endpoint is tenant-scoped like any other resource. A reconciler marks jobs stuck in `pending` or `running` beyond a threshold and re-enqueues or fails them.

## Worker settings (names differ per framework; the knobs are the same)

| Knob | Setting | Why |
|---|---|---|
| Acknowledgement | After the handler finishes (late ack) | A crash mid-job leads to redelivery instead of loss |
| Reject on worker loss | Enabled | Requeue when the process dies |
| Prefetch | 1 for long jobs | Prevents one worker hoarding jobs while others idle |
| Visibility or ack timeout | Longer than the maximum job runtime | Otherwise the broker redelivers a job that is still running |
| Soft time limit | Below the hard limit (for example 25 of 30 min) | Lets the job clean up partial output |
| Hard time limit | Always set | A hung job must not block a worker forever |
| Max attempts, backoff, jitter | Per job type, explicit | Defaults vary; some engines retry forever |
| Queues | Separate by priority and duration (`default`, `high`, `slow`) | Long exports must not delay password-reset emails |
| Concurrency | Sized to the dependency's capacity | Workers can overload your own database |

## Retry, discard, dead-letter

| Error class | Action |
|---|---|
| Transient (timeout, connection, 429, 503) | Retry with exponential backoff and jitter; honor the provider's `Retry-After` |
| Rate limited with explicit delay | Retry after exactly that delay |
| Permanent (validation, declined, 4xx) | No retry; mark failed with an error code |
| Entity gone (deleted between enqueue and run) | Log and succeed (no-op) |
| Attempts exhausted | Move to dead-letter, mark `dead`, alert |

```sql
CREATE TABLE dead_letters (
  id           bigserial PRIMARY KEY,
  job_id       uuid,
  job_type     text NOT NULL,
  payload      jsonb NOT NULL,
  error        text NOT NULL,
  attempts     int  NOT NULL,
  failed_at    timestamptz NOT NULL DEFAULT now(),
  replayed_at  timestamptz
);
```

Replay tool: select dead letters by type and time range, re-enqueue with the same idempotency key, set `replayed_at`. Alert when the table grows or the oldest unreplayed row is older than an agreed age.

## Idempotent handlers

State guard:

```sql
UPDATE orders SET status = 'shipped', tracking_number = $2
WHERE id = $1 AND status = 'processing';      -- 0 rows: already done or not eligible, log and return
```

Processed-messages table (inbox) in the same transaction as the side effect:

```sql
CREATE TABLE processed_messages (
  consumer     text NOT NULL,
  message_id   uuid NOT NULL,
  processed_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (consumer, message_id)
);
-- in the handler transaction:
INSERT INTO processed_messages (consumer, message_id) VALUES ($1, $2) ON CONFLICT DO NOTHING;
-- 0 rows inserted: duplicate, commit and ack without side effects
```

External side effects:

```text
order = load(order_id)
if order.status == "completed": return                      # done before
receipt = payments.charge(order.total, idempotency_key = job.idempotency_key)   # same key on every attempt
mark_completed(order, receipt.id)                            # conditional update
```

Do not hold a row lock (`SELECT ... FOR UPDATE`) across the external call; the lock does not prevent a duplicate charge after a crash, the idempotency key does.

Uniqueness at enqueue time: a unique job key (`invoice-export:{invoice_id}:{version}`) stops duplicate jobs for the same intent when the queue supports it; the handler still has to be idempotent.

## Scheduled tasks

- Exactly one scheduler process (or a leader lock among replicas); running the scheduler inside every web replica duplicates every task.
- Each run is keyed by its slot (`task-name:2026-10-01T02:00Z`) and records completion, so a duplicate trigger exits early.
- Schedules in UTC; document local-time intent separately.
- Prevent overlap: a run that is still going makes the next trigger skip or wait.
- Catch-up policy: after downtime, run once for the latest missed slot, or each missed slot, decided per task.
- Heavy scheduled work enqueues jobs instead of doing the work in the scheduler process.

## Queue topology: workers are resource profiles, queues are fairness classes

- Define a few worker profiles by pool type and memory cost (for example a control lane for orchestration and schedulers, a high-concurrency threaded lane for I/O-bound waits, small prefork lanes for CPU or memory heavy work), then attach one or more queues to each. A queue is a fairness class: a burst in one class must not delay another class.
- Enforcement differs by pool type. Typically only process-based pools can enforce a hard time limit and terminate a running task; thread and greenlet pools cannot. Route every time-limited task to a process-based lane and have a test fail when a time-limited task is routed to a threaded lane. Wide fan-out cannot use heavy process pools, so keep it on threaded lanes with an explicit deadline inside the task.
- Keep orchestration (callbacks, state-machine advances, schedulers) on its own lane; a callback stuck behind bulk work never finalises its run.
- Two queues on one worker are consumed round-robin by some brokers, so an unbounded burst on one cannot queue ahead of the other. Give import or other latency-critical work its own consumer: raising bulk concurrency does not protect it while every bulk slot is busy.
- Disable prefetch (prefetch multiplier 1) on lanes with long jobs so busy processes do not reserve waiting work.
- Keep routing in one place and test that it matches the local dev command, the compose file and the deployment manifest (every queue consumed, no orphan queue, no time-limited task on a threaded lane). Drift between these is the common cause of a queue nobody consumes.
- Bound admission to expensive external work (global and per-tenant in-flight limits, least-recently-admitted fairness); keep waiting items in the database, not the broker, and replenish slots on completion plus a periodic tick.

## Queue wait versus execution time

- Persist the task ID and an enqueue timestamp before publishing to the broker, so the receipt exists even when publication fails.
- Measure queue waiting and execution separately, each with its own deadline: a job that waited an hour in a queue still gets its full execution budget, and a stuck queue is not mistaken for a slow job.
- Execution starts at the claim: the task atomically sets `started_at` only if its task ID matches the receipt and `started_at` is null. A duplicate or superseded delivery fails the claim and exits, so the same task ID cannot start twice.
- Execution carries a lease. The running task renews it with a heartbeat (for example a 5 minute lease renewed every 30 seconds) but never past the absolute execution limit; progress updates alone must not extend the limit. A reaper (every minute) measures the limit from the claim.
- An expired lease requeues the job with its exact source while attempts remain; only the last lost attempt is blocked as a worker timeout. An attempt that started and was lost with unknown outcome is not repeated automatically when the work is not idempotent: record an explicit "unknown" outcome and let a person retry.
- Fence publication by attempt owner so a late attempt cannot publish a second result.
- Rollout check: before switching a deployment, verify the new consumer is healthy, reads only its queue and registers its task (a health command per queue).

## Chaining and fan-out

| Shape | Use | Rule |
|---|---|---|
| Chain (A then B then C) | Steps depend on previous output | Each step idempotent; persist intermediate results by ID, not in the message |
| Group (parallel) | Independent items | Bound the fan-out; one item's failure must not fail siblings |
| Chord (parallel then callback) | Aggregate after all items | The callback must handle partial failure; record per-item outcomes |

For more than a few steps with waits, compensation or human approval, use a saga or a durable workflow instead of long chains.

## Database-backed queue

For modest throughput, a table queue avoids a new infrastructure component:

```sql
-- claim up to 10 jobs; concurrent workers skip rows locked by others
UPDATE jobs SET status = 'running', started_at = now(), attempts = attempts + 1
WHERE id IN (
  SELECT id FROM jobs
  WHERE status = 'pending' AND run_at <= now()
  ORDER BY run_at
  LIMIT 10
  FOR UPDATE SKIP LOCKED
)
RETURNING *;
```

Needs the `run_at` column for delays and backoff, an index on `(status, run_at)`, and the reconciler for `running` jobs whose worker died. Dedicated brokers win at high throughput and fan-out.

## Testing

- Run handlers synchronously in tests (eager or inline mode) and propagate exceptions.
- Retry path: mock the dependency to raise a transient error, assert a retry is scheduled (in eager mode only the first attempt runs; assert the retry request, not the total call count).
- Permanent error: no retry, dead-letter row written.
- Missing entity: handler returns without raising.
- Duplicate delivery: run the same message twice, assert one side effect.
- Enqueue assertions in request tests: fake the queue and assert the job type and payload.

## Metrics and alerts

| Metric | Alert when |
|---|---|
| Queue depth per queue | Growing for longer than N minutes |
| Age of oldest pending message | Above the queue's SLA |
| Job duration p95 per type | Approaching the hard time limit |
| Retry rate, failure rate per type | Spike against baseline |
| Dead-letter count and oldest age | Any new row for critical types |
| Workers alive | Below the expected count |
