# Database error patterns

PostgreSQL, MySQL, SQLite, MongoDB and Redis. Explanations only; schema and query work belongs to the database methods, fixes to `debug-root-cause`. PostgreSQL errors carry a SQLSTATE code (for example `40P01`); MySQL errors carry a numeric code (for example `1062`). Quote the code in the explanation.

## Connection and authentication

| Signature | Means | Typical causes | Look at |
|---|---|---|---|
| `connect ECONNREFUSED {host}:5432` / `could not connect to server` / `Can't connect to MySQL server` | nothing listening | database not running, wrong port, wrong host inside a container network | `pg_isready -h {host} -p {port}`, `mysqladmin ping`, the connection string host |
| `password authentication failed for user "{u}"` / `Access denied for user '{u}'@'{host}'` | credentials rejected | wrong password or user for this environment, auth method mismatch (`pg_hba.conf`), host-scoped MySQL user | which environment's credentials are loaded (names only, never print the value) |
| `database "{db}" does not exist` / `Unknown database '{db}'` | name not created on that server | wrong server, setup or migration never ran | `\l` / `SHOW DATABASES` on the server actually connected to |
| `too many connections` / MySQL 1040 | connection limit reached | leaked connections, pool size times instance count above the server limit | `pg_stat_activity` / `SHOW PROCESSLIST`; pool release in `finally` blocks |
| connection or acquire timeout from the pool | no free connection in time | pool exhausted by slow queries or leaks | pool metrics, long-running queries |
| `MongoServerSelectionError` / Mongoose `buffering timed out after 10000ms` | driver never reached a server | server down, wrong URI, queries issued before connecting | connection lifecycle: connect first, then serve |
| Redis `ECONNREFUSED` | Redis not reachable | service down, wrong host or port | `redis-cli -h {host} ping` |

## Schema and query

| Signature | Means | Typical causes |
|---|---|---|
| `syntax error at or near "{token}"` / MySQL 1064 | SQL does not parse | reserved word as identifier, missing comma, string quoted with double quotes in PostgreSQL (double quotes mean identifiers) |
| `column "{c}" does not exist` / `Unknown column '{c}'` | no such column in the queried relation | typo, case sensitivity of quoted identifiers in PostgreSQL, wrong table alias, migration not applied |
| `relation "{t}" does not exist` / `Table '{db}.{t}' doesn't exist` | no such table in the searched schema | migrations not run, wrong schema or database, `search_path` |
| `duplicate key value violates unique constraint "{name}"` / MySQL 1062 / Mongo `E11000` | insert or update would duplicate a unique value | retry of a non-idempotent insert, race between check and insert, missing upsert |
| `insert or update ... violates foreign key constraint` / MySQL 1452 | referenced row missing | child written before parent, parent deleted, wrong ID |
| `null value in column "{c}" violates not-null constraint` / MySQL 1048 | required value missing | field not mapped by the ORM, default not set |
| `deadlock detected` (SQLSTATE `40P01`) / MySQL 1213 | two transactions wait on each other; one was aborted | inconsistent lock order across code paths, long transactions |
| `could not serialize access` (SQLSTATE `40001`) | serializable or repeatable-read conflict | concurrent transactions; the client is expected to retry |
| `canceling statement due to statement timeout` | query exceeded the configured limit | missing index, large scan, lock wait (`perf-investigator` for slow queries) |
| Redis `WRONGTYPE Operation against a key holding the wrong kind of value` | command does not match the key's type | key reused for a different structure; `TYPE {key}` shows the actual type |
| Redis `OOM command not allowed when used memory > 'maxmemory'` | memory limit reached with a no-eviction policy | missing TTLs, policy `noeviction` |

## Where the cause usually is

- A constraint violation is the database working correctly: the explanation points at the code path that produced the invalid write, not at the constraint.
- "Works locally, fails in staging" for missing tables or columns almost always means migrations differ between environments.
- Deadlocks and serialization failures are expected under concurrency; the questions are lock order and whether the client retries safely.
