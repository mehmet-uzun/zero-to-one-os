---
name: sql-query-writing-tuning
description: "Write correct SQL or speed up a slow query: natural language to SQL, EXPLAIN ANALYZE, index suggestions, sargable rewrites, keyset pagination, window functions, deadlocks. SQL sorgusu yaz, yavaş sorgu optimizasyonu, sorgu planı, indeks önerisi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# SQL query writing and tuning

Write correct, fast SQL and fix slow queries by measuring first. Schema design is in `data-modeling`; engine syntax, config and catalog diagnostics are in `sql-engine-patterns`.

## When to use
- Turning a plain-language question into SQL (joins, aggregation, windows, CTEs, upserts).
- A query, endpoint or report is slow: read the plan, find the costly node, fix it.
- Deciding which index to add, or why an existing one is not used.
- Pagination, bulk writes, counts, deadlocks and lock waits.

## When not to use
- Designing tables and relationships: `data-modeling`.
- Engine-specific DDL, types, pooling, backups: `sql-engine-patterns`.
- N+1 caused by ORM lazy loading belongs to the ORM guidance; the SQL-side fix (batch or join) is covered here.
- Whole-database audits: broader review work, not a single-query fix.

## Writing SQL from a request
Translate in this order: nouns to tables, verbs to JOINs, adjectives and conditions to WHERE, "total/average/count" to GROUP BY, "top/latest/highest" to ORDER BY plus LIMIT.
1. Confirm the engine and the actual table and column names (read the schema; do not invent).
2. Write explicit column lists, explicit JOIN ... ON, parameterized values (never string concatenation).
3. Run it with a small LIMIT or on a copy first; for UPDATE and DELETE run the same WHERE as a SELECT first and check the count.
4. Templates (PostgreSQL syntax; dialect notes in `sql-engine-patterns`):
```sql
-- Top N per group
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY department_id ORDER BY salary DESC) AS rn
  FROM employees
) ranked WHERE rn <= 3;

-- Running total
SELECT date, amount,
  SUM(amount) OVER (ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
FROM transactions;

-- Gap detection
SELECT curr.id, curr.seq_num, prev.seq_num AS prev_seq
FROM records curr
LEFT JOIN records prev ON prev.seq_num = curr.seq_num - 1
WHERE prev.id IS NULL AND curr.seq_num > 1;

-- Upsert
INSERT INTO settings (key, value, updated_at) VALUES ('theme', 'dark', now())
ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = EXCLUDED.updated_at;
```
More patterns (joins, LATERAL, recursive CTEs, GROUPING SETS, FILTER, JSON): [references/analitik-sorgular.md](references/analitik-sorgular.md).

## Tuning workflow
1. **Measure first.** Get the real plan and time before changing anything.
   ```sql
   EXPLAIN (ANALYZE, BUFFERS) <query>;        -- PostgreSQL
   EXPLAIN ANALYZE <query>;                   -- MySQL 8.0.18+, MariaDB uses ANALYZE <query>
   EXPLAIN FORMAT=JSON <query>;               -- MySQL, no execution
   EXPLAIN QUERY PLAN <query>;                -- SQLite
   ```
   `ANALYZE` runs the statement. For INSERT, UPDATE, DELETE wrap it in a transaction and roll back, and never do it on production for a write. See [references/plan-okuma.md](references/plan-okuma.md).
2. **Find the costliest node and the critical path**: largest actual time or buffers, scans on big tables, nested loops with many iterations, sorts that spill to disk.
3. **Compare estimated vs actual rows.** A large gap (roughly 10x or more) means stale statistics: run `ANALYZE <table>` and re-measure before touching indexes.
4. **Decide the fix** in this order: (a) rewrite the query, (b) add or adjust an index, (c) fix statistics or settings, (d) precompute (materialized view, summary table, cache). The best query is the one you do not run.
5. **Change one thing at a time**, re-run the plan, compare before and after.
6. **Report** before/after plan summary and timing, the exact change, and the write-cost trade-off.

### Rules
- Show the plan and time before and after; no claim without both.
- The result set must stay identical: compare row counts and a checksum or EXCEPT diff on representative data.
- Do the experiment on a throwaway copy (dump and restore, template database, local container, or provider branch), not on the primary. Name the copy explicitly (it is not a git branch), and clean up every temporary copy at the end.
- Judge indexes against data distribution and write load; test with production-like volume, not 10 rows. Warn when behavior will change as data grows.
- Route writes to the primary and tolerant reads to replicas; never read-your-writes from a replica.

### Index suggestion checklist
- Columns in WHERE with high selectivity; JOIN keys (foreign keys); ORDER BY columns combined with LIMIT.
- Composite order: equality columns first, then range, then sort. `(a, b)` serves `a = ?` and `a = ? AND b > ?`, not `b = ?`.
- Partial index for a constant filter (`WHERE status = 'pending'`); covering index (`INCLUDE`) for index-only scans; expression index for `LOWER(col)` lookups.
- Skip low-cardinality columns on their own (booleans, 2-3 value status), unless partial.
- Every index costs inserts, updates, disk and vacuum: confirm the planner uses it and the query got faster, otherwise drop it.
- Build on live tables without blocking writes (`CREATE INDEX CONCURRENTLY` in PostgreSQL; online DDL in MySQL).
- Candidate finder (PostgreSQL): tables with many sequential-scan rows read:
  ```sql
  SELECT schemaname, relname, seq_scan, seq_tup_read, idx_scan,
         seq_tup_read / NULLIF(seq_scan, 0) AS avg_seq_tup_read
  FROM pg_stat_user_tables WHERE seq_scan > 0 ORDER BY seq_tup_read DESC LIMIT 10;
  ```
  Slow-statement and unused-index queries: `sql-engine-patterns` (references/postgresql-tani.md).

### Rewrite table

| Pattern | Rewrite |
|---|---|
| `SELECT *` | explicit column list |
| `WHERE YEAR(created_at) = 2025` (function on column) | `created_at >= '2025-01-01' AND created_at < '2026-01-01'` (sargable), or an expression index |
| Implicit type conversion (`WHERE id = '123'`) | match types in the predicate |
| `NOT IN (SELECT ...)` with NULLs | `NOT EXISTS (SELECT 1 ...)` |
| `COUNT(*) > 0` or `IN (subquery)` for existence | `EXISTS` |
| Correlated subquery in SELECT list | JOIN with aggregation, or `LATERAL` |
| Self-join for ranking, running totals, previous row | window function (`ROW_NUMBER`, `SUM() OVER`, `LAG`) |
| `UNION` when duplicates are impossible or fine | `UNION ALL` |
| `LIKE '%term%'` | full-text index or trigram index |
| `OR` across different columns | `UNION ALL` of two indexed queries (verify with the plan) |
| `ORDER BY RANDOM()` / `RAND()` | `TABLESAMPLE` or sample by key range in the app |
| `DISTINCT` hiding duplicates from a wrong JOIN | fix the join condition; DISTINCT masks the bug |
| Deep `OFFSET` pagination | keyset pagination (below) |
| Exact `COUNT(*)` on a huge table shown in a UI | approximate count (`reltuples` from `pg_class`) or a maintained counter |
| Update loop of single-row statements | one `UPDATE ... FROM (VALUES ...)` or staging table join |
| Same expensive aggregate queried repeatedly | materialized view; `REFRESH MATERIALIZED VIEW CONCURRENTLY` needs a unique index |
| N+1 from application loops | one batch query (`WHERE id IN (...)`) or a join |
| Missing WHERE on UPDATE or DELETE | always preview with a SELECT first |

### Keyset pagination
```sql
SELECT id, name, created_at FROM products
WHERE (created_at, id) < (:last_created_at, :last_id)
ORDER BY created_at DESC, id DESC
LIMIT 50;
CREATE INDEX idx_products_cursor ON products (created_at DESC, id DESC);
```
`OFFSET n` reads and discards n rows; cost grows with page depth. Keyset needs a deterministic unique sort key.

### Bulk operations
- Multi-row `INSERT` or `COPY` instead of row-by-row; batch 500 to 1000 rows per statement for ORM-driven loads.
- Large UPDATE: stage the new values in a temp table and `UPDATE ... FROM temp`, or process in id ranges to keep transactions short.
- Backfills in batches with a progress check, committing between batches.

### Concurrency problems
Deadlocks, lock waits, isolation level, queue claiming: [references/eszamanlilik.md](references/eszamanlilik.md).

### Static pre-scan (optional)
`scripts/query_optimizer.py` is a regex pre-scan for common smells (SELECT *, missing WHERE on UPDATE/DELETE, cartesian join, non-sargable predicate, leading wildcard, ORDER BY RANDOM, UNION vs UNION ALL, NOT IN subquery). It reads SQL text only and never connects to a database.
```bash
python3 scripts/query_optimizer.py --query "SELECT * FROM orders WHERE LOWER(email) = 'a'"
python3 scripts/query_optimizer.py --query queries.sql --json
```
Requirements: Python 3, standard library only. A clean scan proves nothing about speed: the plan decides.

## Completion checklist
- [ ] Real plan captured before and after (EXPLAIN ANALYZE on the same data volume).
- [ ] Result set verified identical to the original.
- [ ] Estimated vs actual rows checked; statistics refreshed if they diverged.
- [ ] New index confirmed in the plan, with its write cost stated; unused ones dropped.
- [ ] Partitioned tables: pruning confirmed in the plan.
- [ ] Overall effect confirmed with statement statistics (`pg_stat_statements` or the slow log), not only the single query.
- [ ] Queries are parameterized and bounded (LIMIT or pagination) for user-facing lists.
- [ ] Temporary copies, test indexes and scratch tables removed.

## Pitfalls
- Optimizing without a plan, or from a plan taken on tiny data.
- Adding an index "just in case": slower writes, no proven read gain.
- Fixing a stale-statistics problem with an index.
- Function or cast on an indexed column silently disabling the index.
- Forcing hints (`USE INDEX`, `SET enable_nestloop = off`) as a permanent fix: they hide a planner or statistics issue and rot as data changes.
- Running `EXPLAIN ANALYZE` on a write statement in production.
- Treating a faster query as success when it changed the result.
- `SELECT DISTINCT` and `COUNT(DISTINCT)` used to patch duplicate rows from a bad join.

## References
- [references/plan-okuma.md](references/plan-okuma.md): reading plans, operators, cost, red flags.
- [references/eszamanlilik.md](references/eszamanlilik.md): isolation, locks, deadlocks, queues.
- [references/analitik-sorgular.md](references/analitik-sorgular.md): joins, CTEs, windows, cohort, retention, funnel.
