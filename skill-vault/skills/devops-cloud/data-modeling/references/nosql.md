# Non-relational modeling

Applies to distributed wide-column and key-value stores (Cassandra-style, DynamoDB-style) and, in parts, document stores. Engine-level tuning (TTL, eviction, secondary indexes, data structures): `nosql-engine-patterns`.

## Mental shift

| | Relational | Distributed NoSQL |
|---|---|---|
| Modeling | Entities and relationships | Queries (access patterns) |
| Joins | At read time | Pre-computed at write time (denormalized) |
| Storage | Minimize duplication | Duplicate data for read speed |
| Consistency | ACID | Eventual or tunable |
| Scaling | Vertical first | Horizontal (partitions) |

Rule: in SQL you design a model that can answer any query; in NoSQL you design a model that answers specific queries with one lookup. A query added later usually means a new table or index, so list access patterns first.

## Process
1. List entities.
2. List every access pattern in words ("get user by email", "orders by user, newest first", "orders by status for a day").
3. Design one table (or index) per pattern, each served by a single partition lookup.
4. Check each pattern maps to a table or index, with a stated consistency need.

## Partition key
Data is spread across nodes by partition key. Goal: even distribution of data and traffic.
- Low-cardinality keys (`status`, a boolean, a weekday) create hot partitions capped by one node's throughput. Use high-cardinality keys (user ID, device ID, composite).
- Partition that grows without bound (one user's events forever): split with a time or bucket suffix, e.g. `USER#123#2024-01`. Treat roughly 10 GB per partition as the point to shard.

## Sort / clustering key
Within a partition, rows are ordered by the sort key, which enables range queries (`user_id = X AND date > Y`). Choose it to match the order you read.

## Single-table design (adjacency list)

| PK | SK | Attributes |
|---|---|---|
| `USER#123` | `PROFILE` | name, email |
| `USER#123` | `ORDER#998` | total, status |
| `USER#123` | `ORDER#999` | total, status |

Querying `PK = USER#123` returns the profile and all orders in one request. Use secondary indexes for alternative views (orders by date instead of by user); they are usually eventually consistent.

## Duplication
Store the same data in several tables to serve different patterns (`users_by_id`, `users_by_email`). Cost: you own consistency between copies (batch writes, events, reconciliation).

## Cleanup
Prefer TTL attributes over explicit deletes: deletes become tombstones in LSM stores, and high-velocity deletes (queues) hurt reads.

## Anti-patterns
- Scatter-gather: scanning all partitions to find one item.
- Hot keys: all of one day's or status's data in one partition.
- Filter-based full scans (`ALLOW FILTERING` or scan with filter) in production: the model is wrong.
- Relational modeling in a key-value store with joins in code; embed summaries or duplicate instead.
- Counters and aggregates computed on read; maintain them at write time in a separate table.

## Checklist
- [ ] Every access pattern maps to a table or index.
- [ ] Partition key has enough distinct values to spread traffic.
- [ ] No partition grows without bound; split key defined if it can.
- [ ] Consistency requirement per read pattern is stated and tolerable.
- [ ] Deletion strategy uses TTL where possible.

## Document stores
Embed what is read together and bounded (1:few); reference what is read separately, grows unbounded, or updates often. Watch document size limits. Index the fields you filter on (single, compound with equality first, text, geospatial). Compound index order matters the same way as in SQL.
