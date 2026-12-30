# PostgreSQL: diagnostics, timeouts, pooling, RLS performance

Read-only catalog queries first. For per-query tuning use `sql-query-writing-tuning`.

## Find problems

```sql
-- Foreign keys without a supporting index
SELECT c.conrelid::regclass AS table_name, a.attname AS column_name
FROM pg_constraint c
JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
WHERE c.contype = 'f'
  AND NOT EXISTS (
    SELECT 1 FROM pg_index i
    WHERE i.indrelid = c.conrelid AND a.attnum = ANY(i.indkey)
  );

-- Slowest queries (requires the pg_stat_statements extension; PG13+ column names)
SELECT query, calls, mean_exec_time, total_exec_time
FROM pg_stat_statements
WHERE mean_exec_time > 100
ORDER BY total_exec_time DESC
LIMIT 20;

-- Dead tuples (bloat signal) and last vacuum
SELECT relname, n_dead_tup, last_vacuum, last_autovacuum
FROM pg_stat_user_tables
WHERE n_dead_tup > 1000
ORDER BY n_dead_tup DESC;

-- Unused indexes (check over a representative period; ignore unique/PK indexes)
SELECT indexrelname, idx_scan, pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;

-- Connections by state
SELECT state, count(*) FROM pg_stat_activity GROUP BY state;
```
Enable statistics once: `CREATE EXTENSION IF NOT EXISTS pg_stat_statements;` (also needs `shared_preload_libraries` and a restart on a fresh server). Old guides use `total_time` and `mean_time`; current names are `total_exec_time` and `mean_exec_time`.

Keep statistics fresh: `ANALYZE tablename;` after bulk loads, and make sure autovacuum is running; stale statistics give bad plans. Avoid `VACUUM FULL` at peak hours (exclusive lock).

## Timeouts and limits
```sql
ALTER SYSTEM SET idle_in_transaction_session_timeout = '30s'; -- frees locks held by stuck clients
ALTER SYSTEM SET idle_session_timeout = '10min';              -- PG14+
ALTER SYSTEM SET statement_timeout = '30s';                   -- consider setting per role instead of globally
SELECT pg_reload_conf();
```
Connections cost memory (about 1-3 MB each, more with large `work_mem`). Do not raise `max_connections` blindly. Rule of thumb: `work_mem * max_connections` should stay under about 25% of RAM; a pool of `(cores * 2) + spindles` server connections is a sensible start. Use a pooler instead of more connections.

```sql
-- wrong: unlimited idle-in-transaction
SHOW idle_in_transaction_session_timeout;  -- 0 means disabled
-- right: set it (above), then verify no long idle transactions
SELECT pid, state, state_change, query FROM pg_stat_activity WHERE state = 'idle in transaction';
```

## Connection pooling
Put a pooler (PgBouncer, pgcat or the platform's) between the app and the database; every application needs one.
```ini
# pgbouncer.ini
[databases]
app = host=localhost port=5432 dbname=app

[pgbouncer]
pool_mode = transaction
max_client_conn = 1000
default_pool_size = 25
min_pool_size = 5
reserve_pool_size = 5
server_idle_timeout = 60
client_idle_timeout = 300
```
- **Transaction mode** (connection returned after each transaction): best for most web apps.
- **Session mode**: required when the app uses session state: named prepared statements, temp tables, advisory session locks, `SET` without `LOCAL`.
- Named prepared statements break under transaction pooling (`prepared statement "x" does not exist`). Use unnamed statements (most ORMs and drivers can: node-postgres `prepare: false` style options, JDBC `prepareThreshold=0`), deallocate after use, or use session mode.

## Queue pattern
```sql
UPDATE jobs SET status = 'processing'
WHERE id = (
  SELECT id FROM jobs WHERE status = 'pending'
  ORDER BY created_at LIMIT 1
  FOR UPDATE SKIP LOCKED
) RETURNING *;
```
`SKIP LOCKED` is for queue-like work only; it returns an inconsistent view and must not be used for accounting or integrity-sensitive reads.

## Least privilege and schema
```sql
REVOKE ALL ON SCHEMA public FROM PUBLIC;
-- application role: only what it needs
GRANT USAGE ON SCHEMA public TO app_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
```
Separate migration/admin roles from runtime roles; never grant superuser to an application.

## RLS performance
A function called inside a policy is evaluated per row. Wrap it in a scalar sub-select so it runs once per statement:
```sql
-- wrong: current_setting() evaluated for every row
CREATE POLICY p ON orders USING (user_id = current_setting('app.user_id')::bigint);
-- right: evaluated once, plan caches the result
CREATE POLICY p ON orders USING (user_id = (SELECT current_setting('app.user_id')::bigint));
```
The same applies to any helper function used for identity (for example one provided by a hosting platform). Index every column used in a policy (`user_id`, `tenant_id`). Test policies with a non-superuser role.
