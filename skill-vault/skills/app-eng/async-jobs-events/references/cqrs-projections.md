# CQRS and projections

## When it pays off

| Signal | CQRS helps |
|---|---|
| Read shape differs strongly from the write model (dashboards, search, denormalized lists) | yes |
| Reads outnumber writes by orders of magnitude and need separate scaling | yes |
| Event-sourced write side | yes, projections are how you query it |
| Plain CRUD with simple queries | no; a second model doubles the work |
| Users must always see their own write immediately and you cannot design for lag | only with read-your-writes handling below |

Start without it; split a single hot read path first if needed. Do not adopt CQRS everywhere in a small team.

## Components

| Component | Responsibility |
|---|---|
| Command | Intent to change state (`PlaceOrder`), validated before any change |
| Command handler | Loads the aggregate, enforces invariants, persists, emits events (via outbox or event store) |
| Event | Fact that happened (`OrderPlaced`) |
| Projector | Applies events to one read model; owns its checkpoint |
| Read model | Denormalized tables, search index or cache shaped for queries |
| Query handler | Reads the read model only; never writes |

Commands do not return query data beyond IDs and versions; queries never change state.

## Consistency SLA

Write down the acceptable lag per read model (for example "order list within 2 s at p99") and monitor it. Lag is measured as `now - occurred_at` of the last applied event and as positions behind the head.

Read-your-writes options, cheapest first:

1. Return the new state (or enough of it) in the command response and let the client render it.
2. The command returns the new `aggregate_version`; the query waits (bounded, for example 2 s) until the projection's `last_version` for that aggregate reaches it, then answers; on timeout it answers with a `stale` flag.
3. Read the issuing user's own recent writes from the write model for a short window.

## Idempotent projectors

At-least-once delivery means every event may arrive twice. Two safe designs:

Checkpoint in the same transaction as the read-model write:

```python
async def run_projection(projection, event_source, db, batch_size=100):
    while True:
        async with db.transaction() as tx:
            position = await tx.fetchval(
                "SELECT position FROM projection_checkpoints WHERE name = $1 FOR UPDATE", projection.name)
            events = await event_source.read_after(position, batch_size)
            for event in events:
                if event.type in projection.handles:
                    await projection.apply(tx, event)            # raises on failure: whole batch rolls back
                position = event.position
            await tx.execute(
                "UPDATE projection_checkpoints SET position = $2, updated_at = now() WHERE name = $1",
                projection.name, position)
        if not events:
            await asyncio.sleep(0.5)
```

Per-row version guard (when the read model lives in another store or events arrive per stream):

```sql
UPDATE order_summaries
SET total_cents = total_cents + $2,
    item_count  = item_count + 1,
    last_version = $3
WHERE order_id = $1 AND last_version < $3;      -- replays and duplicates change nothing
```

Increments (`+ 1`, `+ amount`) without one of these guards double-count on replay. Prefer setting absolute values from the event when the event carries them.

## Failure handling

- A failing event stops that projection (the transaction rolls back, the checkpoint stays) and alerts. Fix the code or data, then the projection resumes.
- For a known-bad event that must be skipped, record it in a `projection_parked_events` table with the error, advance explicitly, and review; never skip silently by advancing the checkpoint in an exception handler.
- One projection's failure must not stop the others: each runs and checkpoints independently.

## Rebuilds

- Design every projection to be rebuildable from position zero.
- Rebuild into a new table or index (`order_summaries_v2`), let it catch up to the head, then switch reads atomically (view swap, alias swap, config flag), then drop the old one. Rebuilding in place serves partial data during the rebuild.
- Rebuilds read in larger batches and may run on a separate worker so live projections keep their latency.
- Changing a projection's logic means a rebuild; version the projection name.

## Projection types

| Type | Behavior | Use |
|---|---|---|
| Inline | Updated in the same transaction as the write | Strong consistency for one critical read model; slows writes |
| Live subscription | Applies new events as they arrive | Normal read models |
| Catch-up | Processes history from a position, then switches to live | Rebuilds, new projections |
| Persistent | Stores its checkpoint and resumes after restarts | Every non-inline projection |

## Read model design

- Denormalize for the query: one row per list item with everything the screen needs.
- Different read models for different queries rather than one model with many joins.
- Search projections write documents keyed by entity ID; deletes are explicit events.
- Aggregating projections (daily totals) need the version guard or an idempotent upsert keyed by (date, source event).
- Multi-table projections update all tables in one transaction.

## Monitoring

| Metric | Alert when |
|---|---|
| Lag in seconds per projection | Above the SLA |
| Positions behind head | Growing steadily |
| Projection errors | Any (projection stopped) |
| Parked events | Any new row |
| Rebuild progress | Stalled |
