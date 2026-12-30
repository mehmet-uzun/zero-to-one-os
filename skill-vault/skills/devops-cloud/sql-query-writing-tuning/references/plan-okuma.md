# Reading query plans

## How to explain a plan
1. Take the query and identify the engine (the syntax differs).
2. Run the plan command (see SKILL.md). Read it bottom-up, innermost node first.
3. For each node say in plain words what it reads, how it filters, and how many rows it produces.
4. Compute each node's share of total time (or cost) and mark the critical path, the most expensive chain of nodes.
5. Compare estimated cost with actual time: cost is a planner unit, time is real. Compare estimated rows with actual rows.
6. Flag operations touching more than about 1000 rows without an index, large sorts, hash joins that spill, and parallelism that was possible but not used.
7. Suggest concrete fixes for the costliest node only, then re-measure.

## Sample (PostgreSQL)
```
Limit  (cost=0.43..12.87 rows=20 width=128) (actual time=0.052..0.089 rows=20 loops=1)
  ->  Index Scan Backward using idx_orders_status_created on orders
        (cost=0.43..4521.33 rows=7284 width=128) (actual time=0.051..0.085 rows=20 loops=1)
        Index Cond: (status = 'paid')
        Buffers: shared hit=4
Planning Time: 0.156 ms
Execution Time: 0.112 ms
```

| Field | Meaning |
|---|---|
| `cost=a..b` | estimated startup..total cost (arbitrary units) |
| `rows` | estimated rows at that node |
| `actual time` | real milliseconds (per loop) |
| `actual rows` | real rows; compare with estimate |
| `loops` | how many times the node ran; multiply per-loop time and rows by it |
| `Buffers: shared hit` / `read` | pages from cache / from disk |

## Red flags
- `Seq Scan` with a selective filter on a large table: missing or unusable index.
- `actual rows` far from `rows`: stale statistics (run `ANALYZE`), or correlated columns (extended statistics).
- `Nested Loop` with a high loop count over a large inner side: needs an index on the inner join key, or a hash join.
- `Sort Method: external merge`: spilled to disk; reduce rows, add an index that provides the order, or raise `work_mem` for that session.
- `shared read` much higher than `shared hit`: cold cache or working set larger than memory.
- Large `Rows Removed by Filter`: the filter runs after the read; push it into an index condition.
- Implicit casts in `Filter:` lines: type mismatch defeating an index.

## Operators

### Scans
| Operator | Meaning | Note |
|---|---|---|
| Seq Scan | reads every row | fine on small tables, slow on big ones |
| Index Scan | index lookup then row fetch | good for selective filters |
| Index Only Scan | answered from the index (covering) | fastest; needs visibility map to be fresh |
| Bitmap Index / Heap Scan | collect matching pages, then fetch | medium selectivity, combines indexes |

### Joins
| Operator | Best when |
|---|---|
| Nested Loop | small outer set, indexed inner side |
| Hash Join | medium to large sets, no useful index |
| Merge Join | both inputs already sorted |

### Other
Sort (may spill if `work_mem` is exceeded), Hash Aggregate (GROUP BY via hash), Group Aggregate (pre-sorted input), Limit, Materialize (caches a subresult), Gather and Gather Merge (parallel workers).

## MySQL
- `EXPLAIN FORMAT=JSON` fields: `access_type` (best to worst: `system`, `const`, `eq_ref`, `ref`, `range`, `index`, `ALL`), `rows_examined_per_scan`, `using_index` (covering), `attached_condition` (the filter applied).
- Classic `EXPLAIN` `Extra` warnings: `Using temporary`, `Using filesort`, broad `Using where`.
- `EXPLAIN ANALYZE` (MySQL 8.0.18+) executes the query and adds actual timings.

## SQLite
`EXPLAIN QUERY PLAN` shows `SCAN` (full) vs `SEARCH ... USING INDEX`. `USING COVERING INDEX` means no table lookup.

## Index type quick reference (PostgreSQL)

| Query pattern | Index |
|---|---|
| `col = v`, ranges, `LIKE 'prefix%'`, `ORDER BY` | B-tree |
| `col = v` only, high cardinality | Hash (rarely needed) |
| `LIKE '%sub%'` | GIN with trigrams (`pg_trgm`), or full-text |
| `jsonb @> '{...}'`, arrays `&&`, `tsvector @@` | GIN |
| range overlap, geometry, exclusion | GiST |
| huge append-only, column correlates with disk order | BRIN |
| constant filter on a subset | partial B-tree |
| `SELECT a, b WHERE c = v` | covering (`INCLUDE`) |

## Statistics and maintenance
```sql
ANALYZE orders;   -- PostgreSQL: refresh planner statistics
ANALYZE TABLE orders;   -- MySQL
```
Check autovacuum is keeping up (`n_dead_tup`, `last_autoanalyze` in `pg_stat_user_tables`). MySQL: `sys.schema_unused_indexes` and `sys.schema_redundant_indexes` list index candidates for removal.

## Parameter and cost notes
- Plans for parameterized queries can differ by parameter value (skewed data); test with typical and worst-case values.
- Cardinality estimates multiply across joins, so a small error at the leaves becomes a large one at the root; fix the earliest bad estimate first.
- Estimated memory and temp usage show up as `Sort Method`, `Hash Batches` and `Temp Written` in the plan.
