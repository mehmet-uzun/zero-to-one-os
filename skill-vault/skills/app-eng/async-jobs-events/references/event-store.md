# Event store design

Use event sourcing where the history itself is the requirement: full audit trails, "what was the state at time T", undo, complex workflows with compensations. Elsewhere, state-based persistence plus an outbox is simpler.

## Requirements

| Requirement | Meaning |
|---|---|
| Append-only | Events are immutable facts; never update or delete them (corrections are new events) |
| Ordered | Per stream by version; globally by a position that readers cannot skip |
| Optimistic concurrency | Append succeeds only if the stream is at the expected version |
| Idempotent appends | Re-sending the same event ID does not duplicate it |
| Subscriptions | Consumers read from a checkpoint and continue live |
| Backpressure | Slow consumers fall behind safely instead of exhausting memory |

## Stream and event conventions

- Stream ID includes the aggregate type: `Order-{uuid}`.
- Event metadata: `event_id`, `event_type`, `event_version` (schema), `occurred_at`, `correlation_id`, `causation_id`, `tenant_id`, actor.
- Keep events small and focused on what changed; reference large content by ID.
- Version events from day one.

## Relational schema

```sql
CREATE TABLE events (
  position      bigserial   PRIMARY KEY,
  event_id      uuid        NOT NULL UNIQUE,              -- idempotent appends
  stream_id     text        NOT NULL,
  stream_type   text        NOT NULL,
  version       bigint      NOT NULL,                     -- 1, 2, 3 ... within the stream
  event_type    text        NOT NULL,
  event_version int         NOT NULL,
  data          jsonb       NOT NULL,
  metadata      jsonb       NOT NULL DEFAULT '{}',
  tx_id         xid8        NOT NULL DEFAULT pg_current_xact_id(),   -- for safe global reading
  created_at    timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT stream_version_unique UNIQUE (stream_id, version)      -- the concurrency guard
);
CREATE INDEX events_by_type ON events (event_type);
CREATE INDEX events_by_tx ON events (tx_id, position);

CREATE TABLE snapshots (
  stream_id  text        PRIMARY KEY,
  version    bigint      NOT NULL,
  data       jsonb       NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE subscription_checkpoints (
  subscription_id text        PRIMARY KEY,
  last_tx_id      xid8        NOT NULL,
  last_position   bigint      NOT NULL,
  updated_at      timestamptz NOT NULL DEFAULT now()
);
```

## Append with optimistic concurrency

```python
class ConcurrencyError(Exception):
    pass

async def append(conn, stream_id, stream_type, expected_version, events):
    """expected_version = version the caller loaded (0 for a new stream)."""
    async with conn.transaction():
        try:
            for i, e in enumerate(events, start=1):
                await conn.execute(
                    """INSERT INTO events (event_id, stream_id, stream_type, version, event_type,
                                           event_version, data, metadata)
                       VALUES ($1, $2, $3, $4, $5, $6, $7, $8)""",
                    e.event_id, stream_id, stream_type, expected_version + i,
                    e.type, e.schema_version, json.dumps(e.data), json.dumps(e.metadata))
        except UniqueViolationError as exc:            # driver-specific exception class
            if "stream_version_unique" in str(exc):
                raise ConcurrencyError(f"{stream_id} moved past version {expected_version}") from exc
            raise                                       # duplicate event_id: decide per caller (usually ignore)
```

The unique `(stream_id, version)` constraint is the guard; a separate `SELECT max(version)` check without it races. On `ConcurrencyError` the command handler reloads the stream, re-validates the command against the new state, and retries a bounded number of times, or returns 409.

## Reading the global stream without skipping events

A `bigserial` position is assigned at insert time but becomes visible at commit time. Transaction A can take position 10 and commit after transaction B committed position 11; a reader that already advanced to 11 never sees 10.

Safe options:

1. Read only transactions that can no longer be in flight (PostgreSQL 13+ `xid8` functions):

```sql
SELECT * FROM events
WHERE (tx_id, position) > ($1, $2)                       -- checkpoint
  AND tx_id < pg_snapshot_xmin(pg_current_snapshot())    -- older than every running transaction
ORDER BY tx_id, position
LIMIT 500;
```

2. Serialize appends (one writer, or a global advisory lock in the append transaction): simple, limits write throughput.
3. Use a store or log that assigns positions at commit (purpose-built event stores, log-based brokers).

Per-stream reads (`WHERE stream_id = $1 ORDER BY version`) are unaffected.

Subscriptions save their checkpoint after handling (at-least-once), so handlers are idempotent; see cqrs-projections.md for checkpointing in the same transaction.

## Loading aggregates and snapshots

```text
snapshot = load snapshot for stream (if any)
events   = SELECT ... WHERE stream_id = $1 AND version > snapshot.version ORDER BY version
state    = fold(apply, events, snapshot.data or initial)
```

Write a snapshot every N events (for example 100) or when load time exceeds a budget; snapshots are a cache and can be deleted and rebuilt at any time. Version the snapshot schema; discard snapshots from an older aggregate version.

## Event schema evolution

- Additive, optional fields: same `event_version`; readers supply defaults.
- Breaking changes: new `event_version` plus an upcaster that converts old events to the new shape when read. Stored events are never rewritten in place.
- Renaming an event type: register an alias in the deserializer.
- Keep a test that deserializes a sample of every historical event version.

## Technology categories

| Option | Fits | Watch out |
|---|---|---|
| Relational database (schema above) | Existing relational stack, moderate volume | Global ordering reader (above), table growth and partitioning |
| Purpose-built event store | Pure event sourcing, built-in subscriptions and projections | One more system to run |
| Log-based streaming platform | Very high throughput fan-out | Poor per-stream reads; usually paired with another store for aggregates |
| Cloud key-value database | Serverless stacks | Each append must be a conditional write (item must not exist) or a transaction; plain batch writes are not conditional |

## Backpressure

- Subscribers fetch in bounded batches and only fetch the next batch after the current one is applied.
- Push-based subscriptions use bounded buffers and pause the source when full.
- Monitor lag; a consumer far behind should catch up from the store, not from an in-memory buffer.
