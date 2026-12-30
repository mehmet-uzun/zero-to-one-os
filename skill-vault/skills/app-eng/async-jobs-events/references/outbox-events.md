# Transactional outbox and event delivery

## The dual-write problem

```text
BEGIN; UPDATE orders ...; COMMIT;     then     broker.publish(OrderPaid)
```

A crash between the two loses the event; publishing first and then failing the commit announces something that never happened. Fix: write the event into an outbox table inside the same transaction as the state change; a separate relay publishes it afterwards. Delivery becomes at-least-once, so consumers deduplicate.

## Outbox table

```sql
CREATE TABLE outbox (
  id             bigserial   PRIMARY KEY,
  event_id       uuid        NOT NULL UNIQUE,
  aggregate_type text        NOT NULL,
  aggregate_id   text        NOT NULL,          -- partition / ordering key
  event_type     text        NOT NULL,
  event_version  int         NOT NULL,
  payload        jsonb       NOT NULL,
  headers        jsonb       NOT NULL DEFAULT '{}',   -- correlation_id, causation_id, tenant_id
  created_at     timestamptz NOT NULL DEFAULT now(),
  published_at   timestamptz,
  attempts       int         NOT NULL DEFAULT 0,
  last_error     text
);
CREATE INDEX outbox_unpublished ON outbox (id) WHERE published_at IS NULL;
```

Producer (same transaction as the state change):

```python
async with conn.transaction():
    await orders.save(order, conn)
    for event in order.pop_events():
        await conn.execute(
            """INSERT INTO outbox (event_id, aggregate_type, aggregate_id, event_type,
                                   event_version, payload, headers)
               VALUES ($1, 'Order', $2, $3, $4, $5, $6)""",
            event.event_id, order.id, event.type, event.version,
            json.dumps(event.payload), json.dumps(event.headers))
```

## Relay

```sql
BEGIN;
SELECT * FROM outbox
WHERE published_at IS NULL
ORDER BY id
LIMIT 100
FOR UPDATE SKIP LOCKED;
-- publish each row and wait for the broker's acknowledgement
UPDATE outbox SET published_at = now() WHERE id = ANY ($1);
-- on publish failure: UPDATE outbox SET attempts = attempts + 1, last_error = $2 WHERE id = $3
COMMIT;
```

- Select by `published_at IS NULL`, not by "last published id": a sequence value is assigned at insert time but becomes visible at commit time, so a position-based reader can skip a row that commits late.
- Several relays with `SKIP LOCKED` scale throughput but can reorder events of the same aggregate. When per-aggregate order matters, run one relay (leader) or shard relays by `hash(aggregate_id)`.
- A crash after publishing but before the `UPDATE` republishes the batch: expected, consumers deduplicate by `event_id`.
- Rows with high `attempts` alert; published rows are deleted or archived by a retention job.
- Alternative: change data capture on the outbox table instead of polling; same consumer rules apply.

## Consumer inbox

```text
on message(m):
  BEGIN
    INSERT INTO processed_messages (consumer, message_id) VALUES ('billing', m.event_id)
      ON CONFLICT DO NOTHING
    if 0 rows: COMMIT; ack; return                  # duplicate
    apply side effects (same database, same transaction)
  COMMIT
  ack                                               # after commit; a crash before ack causes a harmless redelivery
```

For side effects in other systems, pass a stable idempotency key derived from `event_id`.

## Event envelope

```json
{
  "event_id": "4f1c2a9e-6b7d-4c1e-9a55-0d2f8e3b7a10",
  "type": "order.paid",
  "version": 2,
  "occurred_at": "2026-10-01T09:30:00Z",
  "aggregate_id": "order-8812",
  "aggregate_version": 7,
  "tenant_id": "9f1c...",
  "correlation_id": "req-77aa",
  "causation_id": "evt-12bc",
  "data": { "order_id": "order-8812", "amount_cents": 4200, "currency": "EUR" }
}
```

- Events are facts in the past tense; they are never edited or deleted after publishing.
- Version from day one. Additive changes (new optional fields) keep the version; renames, removals and meaning changes need a new version, published side by side until consumers migrate.
- Consumers ignore unknown fields and reject unknown major versions to a dead-letter queue instead of guessing.
- Keep payloads small; reference large data by ID or URL.
- Integration events (for other services) are a public contract; domain events inside a service may change freely. Do not leak internal domain events across service boundaries unchanged.

## Choosing the delivery mechanism

| Mechanism | Delivery | Replay | Order | Use for |
|---|---|---|---|---|
| Fire-and-forget pub/sub | At most once; offline subscribers miss messages | No | None guaranteed | Cache invalidation broadcasts, presence, live UI hints |
| Durable stream or log with consumer groups | At least once with acknowledgement | Yes, within retention | Per partition or key | Domain and integration events, projections, audit feeds |
| Work queue | At least once, competing consumers, per-message ack, dead-letter | No (after ack) | Not guaranteed with parallel consumers | Commands and jobs |

Rule: if losing the message would be a bug, it is not fire-and-forget. Cap stream length or retention explicitly so storage stays bounded, and size retention to cover the longest consumer outage you must recover from.

## Ordering

- Brokers order per partition or key, never globally across partitions. Partition by aggregate ID when per-entity order matters.
- Consumers detect out-of-order or duplicate events with `aggregate_version`: apply only if `aggregate_version = last_applied + 1`; park or retry when a gap appears; ignore if `<= last_applied`.
- Parallel consumers on one partition destroy order; keep one consumer per partition for ordered streams.

## Consumer failures

- Transient error: do not ack; let the broker redeliver with backoff (or re-publish to a delay queue).
- Permanent error or poison message: move to a dead-letter queue with the error and attempt count after N attempts; do not block the partition forever.
- Alert on dead-letter growth; provide a replay command that re-publishes with the original `event_id`.
