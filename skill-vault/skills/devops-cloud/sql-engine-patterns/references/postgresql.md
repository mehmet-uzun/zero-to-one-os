# PostgreSQL: rules and decision points

Rules for designing or reviewing a PostgreSQL schema. Full type catalog, workload patterns, extensions and JSONB indexing: `postgresql-ayrinti.md`. Diagnostics, timeouts, pooling, RLS performance: `postgresql-tani.md`.

## Core rules
- Define a **PRIMARY KEY** on reference tables. Event and log data may not need one. Prefer `BIGINT GENERATED ALWAYS AS IDENTITY`; use `UUID` only when global uniqueness or opacity is needed.
- **Normalize to 3NF first**; denormalize only for measured, high-value reads.
- **NOT NULL** wherever semantically required; **DEFAULT** for common values.
- Index the access paths you query: PK and unique (automatic), **foreign key columns (manual)**, frequent filters and sorts, join keys.
- Prefer `TIMESTAMPTZ` for event time, `NUMERIC` for money, `TEXT` for strings, `BIGINT` for integers, `DOUBLE PRECISION` for floats.

## Gotchas
- **Identifiers**: unquoted names fold to lowercase. Use `snake_case`; avoid quoted mixed-case names.
  ```sql
  -- wrong: "UserId" must be quoted forever
  CREATE TABLE "Users" ("UserId" bigint);
  -- right
  CREATE TABLE users (user_id bigint);
  ```
- **UNIQUE and NULL**: UNIQUE allows multiple NULLs. Use `UNIQUE NULLS NOT DISTINCT (...)` (PG15+) to allow only one.
- **FK columns are not indexed automatically.** Add the index (joins, and parent delete/update locking).
- **No silent coercion**: overflow raises an error (999 into `NUMERIC(2,0)` fails) instead of truncating.
- **Sequences and identity have gaps** after rollbacks and crashes. Normal; do not "fix".
- **Heap storage**: no clustered primary key; `CLUSTER` is a one-off reorganization not maintained on later inserts.
- **MVCC**: updates and deletes leave dead tuples that vacuum reclaims; avoid hot, wide-row churn.
- **Volatile default on a new NOT NULL column** (`now()`, `gen_random_uuid()`) rewrites the whole table; non-volatile defaults are fast.

## Types

| Use | Type |
|---|---|
| IDs | `BIGINT GENERATED ALWAYS AS IDENTITY`; distributed or opaque: `UUID` via `uuidv7()` (PG18+) or `gen_random_uuid()` |
| Numbers | `BIGINT`; `DOUBLE PRECISION` over `REAL`; `NUMERIC(p,s)` for money and exact decimals |
| Strings | `TEXT` (+ `CHECK (length(col) <= n)` if a limit is needed); `BYTEA` for binary |
| Case-insensitive match | expression index on `LOWER(col)`; `CITEXT` only when a constraint must be case-insensitive |
| Time | `TIMESTAMPTZ`, `DATE`, `INTERVAL`; `now()` is transaction start, `clock_timestamp()` is wall clock |
| Boolean | `BOOLEAN NOT NULL` unless tri-state is required |
| Enum | `CREATE TYPE ... AS ENUM` only for small, stable sets; evolving values: `TEXT` + `CHECK` or a lookup table |
| Semi-structured | `JSONB` (not `JSON`) with GIN, for optional attributes only |

### Types to avoid

| Avoid | Use instead |
|---|---|
| `timestamp` (without time zone) | `timestamptz` |
| `char(n)`, `varchar(n)` | `text` (+ `CHECK` on length) |
| `money` | `numeric` |
| `timetz` | `timestamptz` |
| `timestamptz(0)` or any precision | `timestamptz` |
| `serial` | `generated always as identity` |
| Random UUID as clustered-style PK on big tables | `bigint` identity, or time-ordered `uuidv7()` |

```sql
-- wrong
CREATE TABLE orders (id serial, total money, created timestamp, note varchar(255));
-- right
CREATE TABLE orders (
  order_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  total NUMERIC(10,2) NOT NULL CHECK (total >= 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  note TEXT CHECK (length(note) <= 255)
);
```

## Constraints
- **PK**: implicit UNIQUE + NOT NULL, creates a B-tree index.
- **FK**: state `ON DELETE / ON UPDATE` (`CASCADE`, `RESTRICT`, `SET NULL`, `SET DEFAULT`); index the referencing column; `DEFERRABLE INITIALLY DEFERRED` for circular dependencies checked at commit.
- **UNIQUE**: B-tree index; multiple NULLs unless `NULLS NOT DISTINCT`. Sparse-unique column: partial unique index `WHERE col IS NOT NULL`.
- **CHECK**: row-local, NULL passes (three-valued logic), so pair with NOT NULL: `price NUMERIC NOT NULL CHECK (price > 0)`.
- **EXCLUDE**: prevents overlaps, e.g. `EXCLUDE USING gist (room_id WITH =, booking_period WITH &&)` stops double booking (needs a GiST-capable type; `btree_gist` for scalar equality).

## Index types

| Type | Use |
|---|---|
| B-tree | default: `=`, `<`, `>`, `BETWEEN`, `ORDER BY` |
| Composite | leftmost-prefix rule: `(a,b)` serves `a = ? AND b > ?`, not `b = ?`; equality columns first, then range |
| Covering | `CREATE INDEX ON t (id) INCLUDE (name, email)` for index-only scans |
| Partial | hot subsets: `CREATE INDEX ON t (user_id) WHERE status = 'active'`; the query must include the same predicate |
| Expression | `CREATE INDEX ON t (LOWER(email))`; the query must use the identical expression |
| GIN | JSONB containment and existence, arrays, full-text (`tsvector`). Not GiST for text search: GIN is the right choice |
| GiST | ranges, geometry, exclusion constraints |
| BRIN | very large, naturally ordered data (time series) at tiny storage cost; works when disk order correlates with the column |

Create indexes on live tables with `CREATE INDEX CONCURRENTLY` (cannot run inside a transaction). Each index slows writes: add on evidence, drop unused ones.

## Partitioning
- Use for large tables (rule of thumb above 100M rows, or about 10M when pruning clearly helps) whose queries consistently filter on the partition key, or whose maintenance (pruning, bulk replace) follows a key.
- **RANGE** for time series, **LIST** for discrete values, **HASH** for even spread without a natural key. TimescaleDB automates time partitioning, retention and compression.
- Use declarative partitioning; do not use table inheritance.
- Limits: no global UNIQUE, so include the partition key in PK/UNIQUE. Foreign keys from a partitioned table need PG11+; foreign keys referencing a partitioned table need PG12+. Older versions need triggers.
- Planner prunes partitions through their constraints (created automatically by declarative partitioning).
```sql
CREATE TABLE events (
  id BIGINT GENERATED ALWAYS AS IDENTITY,
  event_type TEXT NOT NULL,
  payload JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);
CREATE TABLE events_2024_01 PARTITION OF events
  FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```

## Examples
```sql
CREATE TABLE users (
  user_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email TEXT NOT NULL,
  name TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX ON users (LOWER(email));
CREATE INDEX ON users (created_at);

CREATE TABLE orders (
  order_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(user_id),
  status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','PAID','CANCELED')),
  total NUMERIC(10,2) NOT NULL CHECK (total > 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON orders (user_id);
CREATE INDEX ON orders (created_at);

-- JSONB attributes with a generated, indexable scalar
CREATE TABLE profiles (
  user_id BIGINT PRIMARY KEY REFERENCES users(user_id),
  attrs JSONB NOT NULL DEFAULT '{}',
  theme TEXT GENERATED ALWAYS AS (attrs->>'theme') STORED
);
CREATE INDEX profiles_attrs_gin ON profiles USING GIN (attrs);
```

## Safety
- No destructive DDL on production without a backup and rollback plan; validate on staging.
- PostgreSQL DDL is transactional: `BEGIN; ALTER TABLE ...; ROLLBACK;` is a safe rehearsal (except `CONCURRENTLY` operations).
