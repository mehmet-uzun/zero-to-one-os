---
name: postgres
description: "Execute and optimize PostgreSQL queries. Use when working with PostgreSQL databases, writing SQL, optimizing queries, or designing schemas."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# PostgreSQL Skills

## Purpose
Write safe, optimized PostgreSQL queries and design efficient schemas.

## Query Safety
- ALWAYS use parameterized queries (never string concatenation)
- Default to READ-ONLY unless explicitly asked to write
- Use EXPLAIN ANALYZE to check query plans
- Set statement_timeout for long-running queries
- Use transactions for multi-step operations

## Common Patterns

### Performance
- Use indexes on WHERE, JOIN, ORDER BY columns
- Prefer `EXISTS` over `IN` for subqueries
- Use `LIMIT` with `OFFSET` for pagination (or better: keyset pagination)
- Avoid `SELECT *` — specify columns
- Use `VACUUM ANALYZE` after bulk operations

### Schema Design
- Use appropriate data types (don't store dates as text)
- Add NOT NULL constraints where applicable
- Use foreign keys for referential integrity
- Consider partitioning for large tables
- Use JSONB for flexible schema (not JSON)

### Useful Queries
```sql
-- Table sizes
SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC;

-- Slow queries
SELECT query, calls, mean_exec_time, total_exec_time FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;

-- Index usage
SELECT indexrelname, idx_scan, idx_tup_read FROM pg_stat_user_indexes ORDER BY idx_scan ASC;

-- Lock monitoring
SELECT pid, relation::regclass, mode, granted FROM pg_locks WHERE NOT granted;
```
