# Concurrency: isolation, locks, deadlocks, queues

## Isolation levels

| Level | Dirty read | Non-repeatable read | Phantom | Use |
|---|---|---|---|---|
| READ UNCOMMITTED | yes | yes | yes | never recommended |
| READ COMMITTED | no | yes | yes | PostgreSQL default; general OLTP |
| REPEATABLE READ | no | no | yes (no in MySQL InnoDB) | consistent multi-statement reads, financial calculations |
| SERIALIZABLE | no | no | no | billing, inventory with strict invariants; be ready to retry on serialization failure |

MySQL InnoDB defaults to REPEATABLE READ; PostgreSQL to READ COMMITTED. Higher levels need a retry loop for serialization failures and deadlocks.

## Keep transactions short
Do validation and external calls (HTTP, payment APIs) before opening the transaction; hold locks only for the write.
```sql
-- wrong: lock held while the app waits on a 2-5 s API call
BEGIN;
SELECT * FROM orders WHERE id = 1 FOR UPDATE;
-- ... HTTP call ...
UPDATE orders SET status = 'paid' WHERE id = 1;
COMMIT;

-- right: call first, then a guarded single statement
BEGIN;
UPDATE orders SET status = 'paid', payment_id = $1
WHERE id = $2 AND status = 'pending'
RETURNING *;
COMMIT;
```
Guard runaway statements: `SET statement_timeout = '30s';` (or `SET LOCAL statement_timeout = '5s';` inside a transaction). MySQL: `innodb_lock_wait_timeout`.

## Deadlock prevention
1. Acquire locks in a consistent order (sort by id) in every code path.
2. Keep transactions short.
3. Index the predicates of UPDATE, DELETE and locking reads, so fewer rows are locked.
4. Use a single statement to update several rows when possible.
5. On deadlock, roll back and retry the whole transaction with a bounded retry count and backoff.

```sql
-- wrong: A updates row 1 then 2, B updates row 2 then 1 -> deadlock
-- right: lock in id order first
BEGIN;
SELECT * FROM accounts WHERE id IN (1, 2) ORDER BY id FOR UPDATE;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;
-- or one statement
UPDATE accounts SET balance = balance + CASE id WHEN 1 THEN -100 WHEN 2 THEN 100 END
WHERE id IN (1, 2);
```
Detection: PostgreSQL `SELECT datname, deadlocks FROM pg_stat_database WHERE deadlocks > 0;` with `log_lock_waits = on` and `deadlock_timeout = '1s'`; MySQL `SHOW ENGINE INNODB STATUS\G` right after the event (later events overwrite it).

## Advisory locks (PostgreSQL)
Coordinate application-level work without dummy rows.
```sql
-- transaction-scoped: released at commit or rollback
BEGIN;
SELECT pg_advisory_xact_lock(hashtext('daily_report'));
-- exclusive work
COMMIT;

-- non-blocking attempt
SELECT pg_try_advisory_lock(hashtext('resource_name'));   -- true or false
SELECT pg_advisory_unlock(hashtext('resource_name'));     -- session-level locks need an explicit unlock
```
Session-level advisory locks do not work under transaction-mode pooling; use the `xact` variants there.

## Queue claiming with SKIP LOCKED
Workers take different rows without waiting on each other.
```sql
UPDATE jobs
SET status = 'processing', worker_id = $1, started_at = now()
WHERE id = (
  SELECT id FROM jobs
  WHERE status = 'pending'
  ORDER BY created_at
  LIMIT 1
  FOR UPDATE SKIP LOCKED
)
RETURNING *;
```
Use only for queue-like work; it returns an inconsistent view and is wrong for accounting reads. Index `(status, created_at)` (partial on `status = 'pending'` helps). Add a visibility timeout for crashed workers.

## Optimistic locking
`version` column: `UPDATE t SET ..., version = version + 1 WHERE id = ? AND version = ?`; zero rows updated means someone else changed it: reload and retry or report a conflict.

## Retry policy
Retry only on deadlock (`40P01` in PostgreSQL, error 1213 in MySQL) and serialization failure (`40001`). Bounded attempts, exponential backoff with jitter, whole transaction replayed, operations idempotent.

## Pagination and bulk writes under concurrency
Keyset pagination stays stable while rows are inserted; offset pagination skips or repeats rows. Batch INSERT and UPDATE in chunks (500 to 1000 rows) and commit between chunks to avoid long locks.
