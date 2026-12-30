# MySQL and MariaDB

Schema, query, indexing, transaction, replication and connection-pool patterns for production backends. Check the exact engine and version before using a feature-specific pattern; MySQL and MariaDB have diverged in several SQL details.

## Version check
```sql
SELECT VERSION();
SHOW VARIABLES LIKE 'version_comment';
```
Keep guidance separate where syntax differs:
- MySQL documents row aliases as the replacement for `VALUES(col)` in `ON DUPLICATE KEY UPDATE`; `VALUES(col)` is deprecated there.
- MariaDB documents `VALUES(col)` as the supported way; use it for MariaDB or mixed fleets.
- `SKIP LOCKED` is for queue-like work only. It skips locked rows and returns an inconsistent view; never use it for accounting or integrity-sensitive reads.

## Schema defaults
```sql
CREATE TABLE orders (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    account_id BIGINT UNSIGNED NOT NULL,
    status VARCHAR(32) NOT NULL,
    total DECIMAL(15, 2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at DATETIME NULL,
    PRIMARY KEY (id),
    KEY idx_orders_account_status_created (account_id, status, created_at),
    KEY idx_orders_active (account_id, deleted_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

| Use case | Prefer | Avoid |
|---|---|---|
| Surrogate primary keys | `BIGINT UNSIGNED AUTO_INCREMENT` | `INT` on tables that can pass 2B rows |
| UUID lookup keys | `BINARY(16)` with conversion helpers | `VARCHAR(36)` primary keys on hot tables |
| Money, exact quantities | `DECIMAL(p, s)` | `FLOAT`, `DOUBLE` |
| User-facing text | `utf8mb4` tables and indexes | `utf8` / `utf8mb3` defaults |
| Application timestamps | `DATETIME` with UTC managed by the app | assuming `DATETIME` stores zone metadata |
| Soft deletes | `deleted_at DATETIME NULL` plus scoped indexes | filtering soft-deleted rows without an index |
| Extensible status values | lookup table or constrained `VARCHAR` | `ENUM` when values change often |

MySQL DDL implicitly commits: it is not transactional, so rehearse on a copy and plan the rollback script by hand. Check that online DDL (`ALGORITHM=INPLACE/INSTANT`, `LOCK=NONE`) applies to the specific change before running it on a large table.

## Indexing
Composite index order: equality predicates first, then range or sort columns.
```sql
CREATE INDEX idx_orders_account_status_created ON orders (account_id, status, created_at);

SELECT id, total FROM orders
WHERE account_id = ? AND status = 'pending' AND created_at >= ?
ORDER BY created_at DESC LIMIT 50;
```
Run `EXPLAIN` before adding or changing an index. Risk signals:

| Field | Signal |
|---|---|
| `type` | `ALL` on a large table |
| `key` | `NULL` although a selective predicate exists |
| `rows` | very high estimate on an interactive path |
| `Extra` | `Using temporary`, `Using filesort`, broad `Using where` |

Each index raises write cost, migration time, backup size and buffer-pool pressure; do not add them blindly. Index foreign key columns deliberately (slow joins and lock-heavy deletes otherwise).

## Query patterns

### Upsert
Cross-engine (MariaDB and mixed fleets):
```sql
INSERT INTO user_settings (user_id, setting_key, setting_value)
VALUES (?, ?, ?)
ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value), updated_at = CURRENT_TIMESTAMP;
```
MySQL row-alias form (confirm the target is MySQL first):
```sql
INSERT INTO user_settings (user_id, setting_key, setting_value)
VALUES (?, ?, ?) AS new
ON DUPLICATE KEY UPDATE setting_value = new.setting_value, updated_at = CURRENT_TIMESTAMP;
```

### Keyset pagination
```sql
SELECT id, name, created_at FROM products
WHERE (created_at, id) < (?, ?)
ORDER BY created_at DESC, id DESC
LIMIT 50;
CREATE INDEX idx_products_created_id ON products (created_at, id);
```
Do not use deep `OFFSET` on large tables: the server scans and discards the skipped rows.

### JSON fields
Use JSON for extension data, not for fields needing heavy relational filtering or constraints. Index a frequently queried path through a generated column; keep foreign keys, ownership, tenancy and lifecycle fields relational.
```sql
CREATE TABLE events (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    payload JSON NOT NULL,
    event_type VARCHAR(64)
        GENERATED ALWAYS AS (JSON_UNQUOTE(JSON_EXTRACT(payload, '$.type'))) STORED,
    KEY idx_events_type (event_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### Full-text search
```sql
ALTER TABLE articles ADD FULLTEXT KEY ft_articles_title_body (title, body);
SELECT id, title, MATCH(title, body) AGAINST (? IN NATURAL LANGUAGE MODE) AS score
FROM articles
WHERE MATCH(title, body) AGAINST (? IN NATURAL LANGUAGE MODE)
ORDER BY score DESC LIMIT 20;
```
Use an external search engine for typo tolerance, complex ranking, cross-table facets, or language-specific analysis.

## Transactions
Keep transactions short and lock rows in a consistent order.
```sql
START TRANSACTION;
SELECT id, balance FROM accounts WHERE id IN (?, ?) ORDER BY id FOR UPDATE;
UPDATE accounts SET balance = balance - ? WHERE id = ?;
UPDATE accounts SET balance = balance + ? WHERE id = ?;
COMMIT;
```
Deadlock and lock-wait checklist:
- Lock rows in a deterministic order across all code paths.
- Do external API calls before the transaction, not inside it.
- Index the predicates used by `UPDATE`, `DELETE` and locking reads.
- On deadlock, roll back and retry the whole transaction with a bounded retry budget.
- Capture `SHOW ENGINE INNODB STATUS\G` soon after a deadlock; later events overwrite it.

Queue-style worker claim (queue workloads only):
```sql
START TRANSACTION;
SELECT id FROM jobs WHERE status = 'pending' ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED;
UPDATE jobs SET status = 'processing', started_at = CURRENT_TIMESTAMP WHERE id = ?;
COMMIT;
```

## Connection pools
SQLAlchemy:
```python
import os
from sqlalchemy import create_engine

engine = create_engine(
    os.environ["DATABASE_URL"],   # mysql+mysqlconnector://user:pass@host/db, from a secret store
    pool_size=10,
    max_overflow=5,
    pool_timeout=30,
    pool_recycle=240,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 5},
)
```
Node.js `mysql2`:
```javascript
import mysql from 'mysql2/promise';

const pool = mysql.createPool({
  host: process.env.DB_HOST,
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  waitForConnections: true,
  connectionLimit: 10,
  queueLimit: 0,
  enableKeepAlive: true,
  keepAliveInitialDelay: 30000,
});
const [rows] = await pool.execute(
  'SELECT id, total FROM orders WHERE account_id = ? LIMIT 50', [accountId]);
```
Keep pool recycling below the server `wait_timeout`: with `wait_timeout = 300`, a `pool_recycle` near 240 s is coherent. `pool_pre_ping` still helps recovery after network or failover events.

## Diagnostics
```sql
SHOW FULL PROCESSLIST;
SHOW ENGINE INNODB STATUS\G
SHOW VARIABLES LIKE 'slow_query_log';
SHOW VARIABLES LIKE 'long_query_time';
-- enable the slow log in a controlled environment
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;
SET GLOBAL log_queries_not_using_indexes = 'ON';
```
`EXPLAIN ANALYZE` executes the statement: use it only when that is safe on production-sized data.

## Replication
Replicas lag. Do not send read-your-own-write paths, checkout flows, permission checks or idempotency-key reads to a replica right after a write; pin them to the primary.
```sql
SHOW SLAVE STATUS\G     -- legacy terminology, still common
SHOW REPLICA STATUS\G   -- newer terminology where supported
```
Check the engine and version before standardizing on one command. Monitor SQL thread health, IO thread health and lag, not only whether the TCP connection is alive.

## Security
```sql
CREATE USER 'app'@'%' IDENTIFIED BY '<from-secret-manager>';
GRANT SELECT, INSERT, UPDATE, DELETE ON appdb.* TO 'app'@'%';
ALTER USER 'app'@'%' REQUIRE SSL;

SELECT user, host FROM mysql.user WHERE user = '';   -- anonymous accounts
DROP USER IF EXISTS ''@'localhost';
DROP USER IF EXISTS ''@'%';
```
- No `ALL PRIVILEGES` or `*.*` for application users.
- Require TLS when traffic crosses hosts or networks.
- Credentials live in the platform secret manager, never in examples, scripts or repository files.
- Separate migration/admin users from runtime users.
- Audit public network exposure and bind addresses before tuning performance.
- Never run DML directly against `mysql.user`; use `CREATE/ALTER/DROP USER`.

## Configuration
Starting point for a dedicated database host (a prompt for review, not a preset):
```ini
[mysqld]
innodb_buffer_pool_size = 4G
innodb_flush_log_at_trx_commit = 1
sync_binlog = 1

max_connections = 300
thread_cache_size = 50

wait_timeout = 300
interactive_timeout = 300
innodb_lock_wait_timeout = 10

slow_query_log = ON
long_query_time = 1
log_queries_not_using_indexes = ON

log_bin = mysql-bin
binlog_format = ROW
binlog_expire_logs_seconds = 604800
```
Size memory, connections, log retention and durability from workload, hardware, backup policy and recovery objectives.

## Backup
```bash
mysqldump --single-transaction --routines --triggers dbname > backup.sql
mysql dbname < backup.sql
# point-in-time: mysqlbinlog --start-datetime="2025-01-01 00:00:00" binlog.000001
```
An untested backup is not a backup: restore into a scratch instance on a schedule and verify.

## Anti-patterns

| Anti-pattern | Risk | Better |
|---|---|---|
| `SELECT *` on hot paths | over-fetching, brittle clients | explicit columns |
| Deep `OFFSET` pagination | linear scans | keyset pagination |
| No index on FK joins | slow joins, lock-heavy deletes | index FKs deliberately |
| Long transactions | lock waits, large undo history | small units of work |
| Application user with admin grants | large blast radius | least-privilege runtime user |
| Pool recycle above `wait_timeout` | stale pooled connections | recycle below timeout, pre-ping |
| Replica reads after writes | stale user-facing state | pin read-after-write to primary |

## Review output format
When reviewing, return: (1) engine and version assumptions; (2) highest-risk correctness, lock, security and migration issues; (3) exact SQL or code changes for the safe path; (4) validation plan: `EXPLAIN`, migration dry run, lock and deadlock check, rollback criteria; (5) MySQL/MariaDB syntax differences that affect the recommendation.

## Related
`sql-engine-patterns` (router), `data-modeling` (schema design), `sql-query-writing-tuning` (query tuning).
