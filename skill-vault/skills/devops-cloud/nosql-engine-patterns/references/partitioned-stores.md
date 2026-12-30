# Partitioned stores (wide-column and DynamoDB-style key-value)

Engines distribute rows across nodes by partition key. Model queries, not entities: joins are precomputed at write time, storage is cheap, reads must be a single lookup.

## Keys
- Partition key: high cardinality (user, device, tenant+bucket). Low-cardinality keys cap throughput at one node.
- Sort / clustering key: orders rows inside the partition and enables range queries (`user_id = X AND ts > Y`). Choose it to match read order.
- Bound growth: add a time or bucket suffix (`USER#123#2025-01`) once a partition can pass roughly 10 GB or millions of rows; keep a rule for which buckets a query must read.
- Write sharding for a genuinely hot key: append a random or hashed suffix (`KEY#0..N`) and read all N in parallel.

## Single-table design (adjacency list)
| PK | SK | Attributes |
|---|---|---|
| `USER#123` | `PROFILE` | name, email |
| `USER#123` | `ORDER#998` | total, status |
| `USER#123` | `ORDER#999` | total, status |

`PK = USER#123` returns the profile and all orders in one request. Sort keys with prefixes allow `begins_with` queries per entity type.

## Denormalization
Same data in several tables for several patterns (`users_by_id`, `users_by_email`). You own consistency between copies: batch writes, change streams or reconciliation jobs.

## Engine notes
Cassandra / ScyllaDB
- Primary key `((partition key), clustering columns)`.
- No joins or aggregates; keep counters in a counter table.
- `ALLOW FILTERING` in production means the model is wrong (full cluster scan).
- Writes are cheap appends to an LSM tree; read efficiency is the constraint.
- Tombstones: avoid delete-heavy patterns such as queues; prefer TTL.
- Consistency is tunable per query (`ONE`, `QUORUM`, `LOCAL_QUORUM`); read plus write levels above the replication factor give read-your-writes.

DynamoDB
- Global secondary index (GSI): alternative key for another pattern; eventually consistent; has its own capacity.
- Local secondary index (LSI): alternative sort key inside the same partition; only at table creation.
- Capacity modes: on-demand for spiky or unknown load, provisioned for steady load; single-table design reduces consumed capacity units.
- TTL attribute: free background expiry without tombstones.
- Strongly consistent reads only on the base table and LSIs.
- Transactions (`TransactWriteItems`) when several items must change together; otherwise idempotent writes with a condition expression.

## Anti-patterns
- Scatter-gather: query every partition for one item.
- Hot keys: all "Monday" data in one partition.
- Relational modeling (`Author` and `Book` tables joined in code); embed summaries or duplicate instead.
- Counters and totals computed at read time.
