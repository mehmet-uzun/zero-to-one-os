# SQLite and cross-engine differences

Use when the target is SQLite, or when the same SQL or migration must run on SQLite and PostgreSQL.

## SQLite specifics
- **`varchar(n)` length is not enforced.** Validate length in the application (or with `CHECK (length(col) <= n)`).
- **Type affinity**: columns accept any value by default; a declared type is a hint. Use `STRICT` tables (3.37+) when you want enforcement.
- **Booleans** are integers 0/1; boolean defaults render differently across engines (`DEFAULT (false)` vs `DEFAULT 0` vs `DEFAULT FALSE`). Let the migration tool or ORM emit them; do not hand-write boolean defaults in raw cross-engine SQL.
- **UUIDs** are stored as text; PostgreSQL has a native `uuid`. Keep ID types consistent per engine.
- **Timestamps** have no zone type: store UTC as ISO-8601 text or integer epoch.
- **JSON**: built-in JSON functions operate on text; PostgreSQL uses `jsonb`.
- **Upsert**: `ON CONFLICT DO UPDATE` and `ON CONFLICT DO NOTHING` work (same syntax as PostgreSQL). `INSERT OR REPLACE` is not the same as `ON CONFLICT DO NOTHING`: `OR REPLACE` deletes and reinserts (overwrites), `DO NOTHING` ignores. Pick the form that matches PostgreSQL semantics for the same code path.
- **NULL behavior**: a UNIQUE constraint on a nullable column allows multiple NULLs; NULLs never match in a JOIN equality. For sparse-unique columns use a partial unique index `WHERE col IS NOT NULL` (supported since 3.8.0).
- **ALTER TABLE**: `RENAME TO` and `RENAME COLUMN` are supported, and prefer `ALTER` over drop-and-recreate (atomic, no data loss risk). Many other changes (changing nullability, dropping constraints) force the tool to recreate the table.
- **Table recreation and foreign keys**: recreating a table that other tables reference with `ON DELETE CASCADE` can wipe rows in the referencing tables when foreign keys are enforced. Run such migrations with `PRAGMA foreign_keys = OFF` inside a manual transaction, then re-enable. Name foreign keys explicitly so that down migrations can target them and recreate cycles do not duplicate them.
- **Concurrency**: one writer at a time; enable WAL (`PRAGMA journal_mode = WAL;`) for concurrent readers, and set a busy timeout.
- **Transactional DDL**: yes, so rehearse migrations inside a transaction.
- **Backup**: `sqlite3 dbname ".backup backup.db"`, safe with concurrent readers.

## Cross-engine differences to handle

| Topic | PostgreSQL | SQLite | Handling |
|---|---|---|---|
| Length limit | enforced | ignored | validate in app |
| UUID type | `uuid` (16 bytes) | text | one ID type per related set |
| Timestamp with zone | `timestamptz` | none | store UTC everywhere |
| UUID generation | `gen_random_uuid()` (PG13+ built in); `uuid_generate_v4()` needs `uuid-ossp` and can fail on managed hosts | none | generate in application code |
| Boolean default | `DEFAULT false` | `DEFAULT 0` | let the tool emit it |
| Engine-only feature | `gen_random_uuid`, RLS, arrays, JSONB | none | put the migration in an engine-specific folder instead of `if (engine)` guards |

## Migration hygiene (any engine)
- Every migration has a working down path, or is declared irreversible when `up` destroys information that a faithful `down` would need. Never leave an empty or broken `down`.
- Test `down` as well as `up`, on each supported engine.
- Data migrations ship with a test: seed rows in the pre-migration schema through raw SQL, run the migration, assert results, include NULL and malformed-value cases and an idempotency check.
- Make row order explicit (`ORDER BY`) when the migration writes rows whose order is observable later.
- Self-hosted databases have unexpected data shapes: keep the old data until the new shape is verified (expand and contract over two releases).
- Do not couple a migration to application entities or constants that may be renamed later.
