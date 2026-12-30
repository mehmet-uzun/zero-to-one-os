# Architecture decisions

## Technology classes and selection criteria

| Class | Choose when | Watch out for |
|---|---|---|
| Relational (PostgreSQL, MySQL, SQLite) | Relationships, integrity, ad-hoc queries, transactions | Horizontal write scaling needs design (partition, shard) |
| Document | Self-contained aggregates, evolving shape | Cross-document transactions and joins |
| Key-value / in-memory | Known-key lookups, cache, sessions, counters | Durability and memory cost |
| Wide-column | Very high write volume, known query shapes, multi-node scale | Query-first modeling, no ad-hoc joins |
| Time-series | Append-only timestamped metrics, retention, downsampling | Update-heavy or relational workloads |
| Graph | Deep traversals over many relationships | Bulk analytics |
| Search engine | Full-text, faceting, relevance ranking | Not a system of record |
| Embedded (SQLite) | Single-process, edge, small apps, tests | Concurrent multi-writer load |

Selection criteria, in order: access patterns and read/write ratio; consistency needs; data volume and growth; operational complexity the team can carry; cost; ecosystem. Polyglot persistence is justified only when one workload clearly does not fit the primary store, and then data synchronization becomes part of the design.

## Consistency
- Strong (ACID): money, inventory, anything with invariants across rows.
- Eventual/BASE: feeds, counters, caches, search indexes; define the staleness you tolerate and how conflicts resolve.
- Distributed transactions: prefer sagas with compensating actions over two-phase commit; make operations idempotent so retries are safe.
- Concurrency: optimistic locking via a `version` column for low contention, pessimistic row locks for high contention, short transactions in both cases.

## Scaling path (in order of cost)
1. Fix indexes and queries.
2. Cache hot reads (cache-aside, with TTL and an invalidation owner).
3. Read replicas (route reads that tolerate lag; keep read-your-writes paths on the primary).
4. Partition large tables (range for time data, hash for even spread, list for tenants or regions).
5. Shard (shard key selection is the hard part: high cardinality, matches the dominant query, avoids cross-shard joins; plan resharding).
6. Vertical scaling is the cheapest first step when it suffices.

## Hierarchical data

| Pattern | Reads | Writes | Use when |
|---|---|---|---|
| Adjacency list (parent_id) | Needs recursive query for subtree | Cheap | Shallow trees, recursive CTE available |
| Materialized path (`/1/4/9/`) | Prefix match for subtree | Moving a node rewrites descendants | Read-heavy, rarely moved |
| Nested sets | Fast subtree and ancestors | Expensive inserts and moves | Read-mostly catalogs |
| Closure table (ancestor, descendant, depth) | Fast any-depth queries | More rows to maintain | Frequent subtree/ancestor queries, referential integrity wanted |

## Temporal data and audit
- Audit trail: append-only log table (who, when, entity, before/after JSON), written in the same transaction as the change.
- History of values: validity range columns (`valid_from`, `valid_to`) with a constraint preventing overlap; slowly changing dimensions in analytics (type 2 keeps history rows).
- Event sourcing: store immutable events, rebuild state by replay, snapshot to bound replay cost; justified when the history is the product, otherwise an audit log is simpler.
- Retention: define archive and delete policy up front (legal holds, deletion-on-request for personal data).

## Migration planning (recommend, do not execute)
- Approaches: big bang (small, offline-tolerant), trickle (dual-write then cutover), parallel run (compare outputs), strangler (move one bounded context at a time).
- Zero-downtime changes use expand and contract: add nullable, deploy writers, backfill in batches, deploy readers, then constrain and drop the old shape.
- Every migration has a down path and a rehearsal on staging with production-sized data. Define rollback triggers and success criteria for the cutover.
- Backup verified before any destructive step.

## Decision record template
```
Decision: <what was chosen>
Context: <requirements, access patterns, scale>
Alternatives considered: <option, why not>
Trade-offs: <what we give up>
Revisit when: <measurable trigger>
```
