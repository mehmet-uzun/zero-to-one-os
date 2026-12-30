# Document stores

## Embed or reference
| Embed when | Reference when |
|---|---|
| Read together, almost always | Read separately |
| Bounded count (one to few) | Unbounded or large and growing |
| Updated together | Updated independently or by many writers |
| Copy staleness is acceptable (snapshot of price, address at order time) | Single source of truth is required |

Hybrid: reference by id and embed a small summary (name, thumbnail) used on list pages; refresh the summary on change or accept staleness by design.

## Limits and growth
- Respect the engine's per-document size limit; unbounded arrays (comments, events) go to a child collection with a parent id.
- Avoid updating a huge document for one small field when write volume is high; split hot fields into a separate document.

## Indexes
- Index every field used in filters and sorts; unindexed queries scan the collection.
- Compound index order: equality fields first, then sort fields, then range fields.
- Partial or sparse indexes for rare fields; text indexes for search; geospatial indexes for location queries.
- TTL index on a date field expires documents automatically.
- Drop unused indexes (each costs write time and memory).

## Consistency and transactions
- Single-document updates are atomic; model so that one invariant lives in one document.
- Multi-document transactions exist but cost throughput; prefer single-document design or idempotent operations.
- Read and write concern (acknowledgement and read-your-writes level) per operation: majority for data that must survive failover.

## Sharding
Shard key with high cardinality, even distribution and presence in common queries; a monotonically increasing key (timestamp, ObjectId) sends all inserts to one shard, so hash it or combine it with a high-cardinality prefix.

## Verification
Use the engine's explain output: expect an index scan with a small examined-to-returned ratio, no collection scan, no in-memory sort on large results.
