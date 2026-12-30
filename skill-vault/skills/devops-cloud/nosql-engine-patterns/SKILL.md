---
name: nosql-engine-patterns
description: "Model and tune non-relational stores: document schema, key-value design, partition key and hot spots, TTL and eviction, secondary indexes, consistency, in-memory data structures. Belge veritabanı şeması, anahtar-değer modelleme, bölüm anahtarı, NoSQL indeks."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# NoSQL engine patterns

Design and tune document, key-value, wide-column and in-memory stores starting from access patterns: partition and key design, hot-spot avoidance, TTL and eviction, secondary indexes, consistency choice and data-structure choice.

## When to use
- Designing collections, tables or key spaces for MongoDB-style document stores, DynamoDB-style key-value stores, Cassandra-style wide-column stores or Redis-style in-memory stores.
- Diagnosing hot partitions, scans, tombstone buildup, runaway memory or stale reads.
- Choosing TTL, eviction policy, secondary indexes or consistency level.

## When not to use
- Deciding whether to use SQL or NoSQL, or entity-relationship design: start with `data-modeling`, then come back here.
- Relational engines (PostgreSQL, MySQL, SQLite): use `sql-engine-patterns`.
- Cache, distributed lock and rate-limit behavior of your service (cache-aside, stampede control, lock safety, limiter algorithms): use `backend-resilience`; this method covers only the store-side structure, keys and TTL.

## Steps
1. **Inventory access patterns first.** List every read and write in words with frequency, latency target, result size, sort order and consistency need ("orders by user, newest first, 50 per page, eventual ok"). A pattern added later usually means a new table, index or key space.
2. **Pick the engine family by the patterns**, not by habit: documents when records are read as a unit and queried by several fields; key-value or wide-column when access is by key with known ranges and scale is horizontal; in-memory structures for derived, expiring or ranked data.
3. **Design keys.** Partition key with high cardinality and even traffic; sort or clustering key in read order; composite keys with a stable prefix (`USER#123`, `ORDER#998`). Bound every partition (time or bucket suffix such as `USER#123#2025-01` when it can grow without limit; roughly 10 GB is the shard point for wide-column stores). Details: [references/partitioned-stores.md](references/partitioned-stores.md).
4. **Shape the data.** Documents: embed what is read together and bounded, reference what is unbounded or updated independently; mind the document size limit. Partitioned stores: denormalize and duplicate per pattern, single-table adjacency lists when it pays. Details: [references/document-stores.md](references/document-stores.md).
5. **Add secondary indexes deliberately.** Each one costs write throughput and storage and is often eventually consistent. Index the fields you filter and sort on; compound order is equality fields, then sort fields, then range fields.
6. **Decide expiry and eviction.** Prefer TTL to explicit deletes (deletes become tombstones in LSM stores). Every key in a cache-like in-memory store gets a TTL. Pick the eviction policy from the data kind. Details: [references/in-memory-stores.md](references/in-memory-stores.md).
7. **State consistency per read pattern.** Strong reads only where stale data is harmful (balances, inventory); eventual or tunable elsewhere. Writes that must touch several items need a transaction primitive or an idempotent retry design.
8. **Plan the aggregates.** No joins or group-by at read time in partitioned stores: maintain counters and rollups at write time or in a separate table.
9. **Review with the checklist below, then prove it with a measurement** (see Verification).

## Checklist
- [ ] Every access pattern maps to one table, index or key space and one lookup.
- [ ] Partition key spreads traffic; no low-cardinality key (`status`, boolean, weekday).
- [ ] No partition, document or key grows without bound; a split rule exists.
- [ ] Every index serves a named pattern; unused ones are removed.
- [ ] TTL or retention is defined for every expiring collection and key space.
- [ ] Consistency need is stated per read; writes spanning items are idempotent or transactional.
- [ ] No full scan, `ALLOW FILTERING` or `KEYS *` on a production path.

## Verification
1. Run each access pattern against a realistic data volume and confirm it uses a key lookup or index (query plan, `explain`, consumed-capacity metrics, `SCAN` instead of `KEYS`).
2. Load test with the real key distribution; check per-partition or per-shard throughput is even and no partition is throttled.
3. Confirm expiry works: write a record with a short TTL and verify it disappears, and check memory or storage stays flat over a soak run.
4. For eventual-consistency reads, test the stale-read window against the product requirement.

## Pitfalls
- Relational modeling in a key-value store with joins in application code.
- Hot key: all of one day's or one status's traffic on a single partition.
- Scatter-gather scans to find one item.
- Unbounded arrays inside documents, or unbounded lists and sets in memory stores.
- High-velocity deletes (queues) in LSM tables: tombstones slow reads.
- Keys without TTL in a cache: memory grows until eviction or failure.
- Large values (over about 100 KB) in an in-memory store: store a reference and fetch from object storage.
- One in-memory instance for cache, queue and primary data with the same eviction policy.

## References
- [references/partitioned-stores.md](references/partitioned-stores.md): wide-column and DynamoDB-style key-value design.
- [references/document-stores.md](references/document-stores.md): embedding, indexing, limits.
- [references/in-memory-stores.md](references/in-memory-stores.md): data structures, key naming, TTL table, eviction, connection handling.
- `data-modeling` (references/nosql.md): the query-first mental model; `backend-resilience`: cache, lock and rate-limit service patterns.
