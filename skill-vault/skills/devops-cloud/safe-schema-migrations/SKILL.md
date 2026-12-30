---
name: safe-schema-migrations
description: "Write, review, apply or roll back schema and data migrations safely: expand-contract, zero-downtime, concurrent index, batched backfill, rollback, drift. Şema/veri migration'ı, kesintisiz geçiş, geri alma, migration testi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Safe schema migrations

Write, review, apply and roll back database migrations so that a deploy never locks a hot table, loses data or leaves environments drifting apart.

## When to use

- Adding, changing or dropping a table, column, index, constraint or foreign key
- Backfilling or transforming existing rows
- Planning a zero-downtime rename, type change or engine/infrastructure move
- Reviewing pending migration files before they run
- Rolling back a migration that already ran
- Writing tests for a migration

## When not to use

- Designing the schema itself (normalization, modelling): use `data-modeling`
- Query tuning unrelated to a schema change
- ORM query code (N+1, transactions): see the `orm-patterns` skill; this skill only covers the ORM's migration commands (`references/araclar.md`)

## Core principles

1. Every change is a migration file. Never alter a shared database by hand.
2. An applied migration is immutable. Editing it causes drift or checksum errors; write a new migration.
3. One logical change per migration. Name it for what it does; "and" in the name means split it.
4. Schema (DDL) and data (DML) changes live in separate migrations. They fail differently, lock differently and test differently.
5. Migrations never import live application models or typed schema objects. They must keep working against the schema as it existed when they were written. Use raw SQL and inline row types.
6. Escape identifiers with the tool's helper; never hand-build quoted names or table prefixes. Parameterize only runtime values; literals that belong to the migration can stay inline.
7. Test against production-sized data. A migration that is instant on 100 rows can lock 10M.
8. In production you move forward only. Down scripts exist for development and tests (see Rollback).

## Steps

1. Detect the project's migration tool (`references/araclar.md`). Use it; do not add a second one. If the tool supports dry-run or SQL preview, use it.
2. Classify the change with the pattern table below and write the safe sequence, not the naive statement.
3. Fill `assets/migration-sablonu.sql` (or the tool's equivalent): UP, DOWN or an explicit irreversible marker, VALIDATION, NOTES (estimated duration, downtime needed, rollback tested).
4. Run the static pre-apply checks (below). Fix every error; justify every warning.
5. Test: build the database up to the migration before yours, seed fixtures in the old shape, run only your migration, assert the result.
6. Apply to a disposable copy first (a restored dump or a throwaway database branch). Apply to shared environments through CI, not from a laptop.
7. Verify with the queries in the VALIDATION block and record the result in the PR.

## Pattern table (PostgreSQL syntax; adapt per engine)

| Change | Safe form |
|---|---|
| Add column | Nullable, or `NOT NULL DEFAULT <constant>` (PG 11+ is metadata-only for non-volatile defaults). Never `NOT NULL` without a default on a populated table. |
| Add NOT NULL later | Add nullable, backfill, then `ADD CONSTRAINT ... CHECK (col IS NOT NULL) NOT VALID`, then `VALIDATE CONSTRAINT` (no long lock), then `SET NOT NULL` (PG 12+ reuses the validated check). |
| Add foreign key | `ADD CONSTRAINT ... FOREIGN KEY ... NOT VALID`, then `VALIDATE CONSTRAINT` in a separate step. Index the referencing column. |
| Add index | `CREATE INDEX CONCURRENTLY IF NOT EXISTS`. It cannot run inside a transaction block: configure the tool to run that file without a wrapping transaction (or, if the ORM cannot generate it, create an empty migration and write the SQL by hand). |
| Drop index | `DROP INDEX CONCURRENTLY IF EXISTS`. |
| Rename column or table | Expand-contract (below). Never a direct rename while old code is running. |
| Change column type | New column, backfill with a cast in SQL, dual-write, switch reads, drop old column later. |
| Drop column | Remove all code references, deploy, wait one release, then drop in a later migration. |
| Drop table | Same as drop column, plus a backup or archive step. Prefer renaming to `_deprecated` for one release first. |
| Large data change | Batched backfill (below), never one `UPDATE` over the whole table. |

Set a short `lock_timeout` (for example 3 to 5 seconds) on DDL against busy tables so a blocked `ALTER` fails fast instead of queueing every other query behind it, and retry.

## Expand-contract (zero-downtime rename or reshape)

```
EXPAND    add new column/table (nullable or defaulted); app writes BOTH old and new
BACKFILL  copy existing rows in batches (separate job); verify counts match
MIGRATE   deploy: app reads NEW, still writes BOTH; verify consistency
CONTRACT  deploy: app uses only NEW; drop old column/table in its own migration, one release later
```

Example timeline:

```
Day 1  migration adds new_status (nullable); app v2 writes status and new_status
Day 2  backfill job fills new_status for existing rows; check no NULLs remain
Day 3  app v3 reads new_status only
Day 7  separate migration drops status
```

If you cannot wait a release between stop-writing and drop, say so in the PR and mark the migration irreversible.

## Batched backfill

- Run it as a separate job or migration, not in the DDL migration.
- Batch size 1,000 to 10,000 rows, keyed by primary key range or `WHERE new_col IS NULL ... LIMIT n`, with a pause between batches. Commit per batch.
- Add an explicit `ORDER BY` (for example `updated_at` or `created_at`) when the order rows are written is observable later (auto IDs, "most recent first" lists).
- Push the transformation into SQL (`UPDATE ... FROM`, `INSERT ... SELECT`). Fall back to application code only when SQL cannot express it, and filter rows in SQL first.
- Dirty and legacy data is the number-one source of backfill bugs: wrap per-row parsing (JSON, dates) in try/catch, log a warning with the row id and skip the row; check for NULL and array/object shape before use; account for every historical shape of the data, not only today's; filter invalid rows in SQL (`WHERE ref_id IS NOT NULL`).
- Do not scan JSON text with `LIKE '%foo%'` on hot tables. Add a real column and backfill it.
- Keep denormalized copies in sync: if the same data lives in two tables, the backfill updates both.
- A `DO $$ ... COMMIT ... $$` loop only works when the tool does not wrap the file in a transaction (`COMMIT` inside a wrapped transaction raises an error). If the tool wraps, run the loop as a separate script or job.
- When copying between tables, compare source and target counts before swapping and abort on mismatch. Silent row loss is the worst failure mode.
- For deletions, keep the old rows until the new location has been observed in production; drop in a follow-up migration.

## Rollback and reversibility

- Production rollback is a new forward migration, not a "down" run against production.
- Down scripts are for development and tests. A down must restore the previous schema, not just drop the new objects, so the up can be re-run cleanly afterwards.
- If the up destroys information a faithful down would need (overwriting backfills, aggregations, encryption without plaintext, drops with data), mark the migration irreversible with the tool's mechanism and say why. Never ship an empty or broken down.
- Rolling back an applied migration (when someone explicitly asks):
  1. Show the current version and the last migrations with their status.
  2. List the data-loss risk (dropped tables or columns, rows created since) and get explicit approval; require a fresh backup confirmation for production.
  3. Run the down inside a transaction where the engine allows it, through the tool's own revert command. Do not edit the migrations table or hand-run SQL: it breaks the tool's bookkeeping.
  4. Verify: migration table matches the expected version, schema diff against the previous schema is empty, foreign key integrity holds.
  5. Record reason and timestamp.
- Engines where the revert wraps table recreation: see the CASCADE warning below.

## Table-recreating ALTER and incoming CASCADE foreign keys

Some engines (notably SQLite, and ORMs that emulate ALTER there) implement add/drop column, change nullability or add a CHECK by copying the table, dropping the original and renaming. Dropping the original fires `ON DELETE CASCADE` from every table that references it and silently deletes child rows.

```
Does the table have incoming FKs with CASCADE?
  no  -> use the normal ALTER
  yes -> is it "add column" where every new column is nullable or has a default?
           yes -> use raw ALTER TABLE ... ADD COLUMN (no recreation)
           no  -> disable foreign key enforcement for this migration
                  (the engine's PRAGMA or the tool's flag), run it in an explicit
                  transaction, re-enable, then run the integrity check
```

On PostgreSQL these operations are in-place and the risk does not apply.

## Parallel branches and migration order

Two branches that each add a migration fork the history. The fork is invisible locally: test suites often run with migrations disabled (for example Django `--nomigrations`), so a stale branch passes locally and breaks on the main branch.

- Make the order explicit and append-only. Keep a manifest (an ORDER file) or rely on strictly increasing timestamps or numbers; a CI check compares it with the base commit and fails when an already-applied entry is reordered, edited or removed, or when a new entry is not at the end.
- Backport and release branches must not diverge from the main branch: in CI, compare the release branch's migration list with the main branch's and require that one is a prefix of the other.
- Before pushing a model change: fetch, rebase onto the base branch, and if the base gained migrations, delete your own (never an applied one) and regenerate it so it takes the next number and depends on the base's newest head. Do not resolve a fork with a merge migration (`makemigrations --merge`, a second Alembic head merged with `alembic merge`) unless the team decided so; renumbering keeps one linear history.
- Static check for a branch's added migrations: its number or timestamp is above the base's highest, no other file reuses it, no `_merge_` file, and the tool's own consistency check (`makemigrations --check`, `alembic heads` showing one head) passes on the merge result, not only on the branch.
- Numbering rules differ per tool (sequential numbers, timestamps, hash chains, Alembic revision graph); adapt the check, keep the principle: one linear history, order enforced by CI.

## Disposable database for an agent session

When an agent runs migrations or seeds, give it a throwaway copy, never the production connection.

- Hand the agent only a connection string for a copy created for this session (a provider branch, a restored dump, a template database or a local container), passed as an environment variable to the commands that need it. The production URL is never in the agent's environment.
- Give the copy an automatic expiry that does not depend on the session ending cleanly, and choose the end-of-session policy explicitly: expire, delete or keep. Do not delete on `/clear` or resume.
- Do not create copies in headless or CI runs by default; those use the pipeline's own test database.
- Scope the provider credential to one project and never print it or the connection string; a pooled connection can break migration tools, so use the direct (non-pooled) connection for DDL.
- Treat such a copy as local in the destructive-change checks only after confirming its host differs from production.

## Static pre-apply checks

Before applying pending migrations, read each file and report `file:line` under three headings: errors (must fix), warnings (justify), info.

| Check | Severity |
|---|---|
| Foreign key target table or column does not exist in the live schema or an earlier migration | error |
| `ADD COLUMN ... NOT NULL` without `DEFAULT` on an existing table | error |
| Up has no down and no irreversible marker | error |
| Down does not undo every object the up creates | warning |
| `DROP TABLE`, `DROP COLUMN`, `TRUNCATE`, unscoped `DELETE`/`UPDATE` | warning (destructive: needs a named approval and backup) |
| Inline `CREATE INDEX` on an existing large table (not concurrent) | warning |
| DDL and DML mixed in one file | warning |
| Missing `IF [NOT] EXISTS` where the tool may re-run the file | info |
| Naming drift (plural table names, snake_case columns, `idx_<table>_<cols>` indexes, explicit constraint names) | info |
| Column type does not match value semantics (numbers or UUIDs in varchar, timestamps without time zone) | warning |
| Reference column without a foreign key, or an FK without an explicit `ON DELETE` | warning |

Also check: foreign key columns are indexed; composite index column order matches the real `WHERE`/`ORDER BY`; sparse unique columns use a partial index (`WHERE col IS NOT NULL`); enum-like columns carry a CHECK constraint with a named constraint. Add an index only when you measured a benefit on realistic data.

Pre- and post-migration data checks (run the SQL, do not assume):

```sql
-- before adding NOT NULL / UNIQUE
SELECT count(*) FROM users WHERE email IS NULL;
SELECT email, count(*) FROM users GROUP BY email HAVING count(*) > 1;
-- orphans before adding a foreign key
SELECT count(*) FROM orders o LEFT JOIN customers c ON c.id = o.customer_id WHERE c.id IS NULL;
-- after a copy or backfill
SELECT (SELECT count(*) FROM old_t) AS src, (SELECT count(*) FROM new_t) AS dst;
```

## Migration tests

Every data migration ships with a test; schema-only migrations can be reviewed by reading.

1. Build a database containing every migration before yours, then run only yours.
2. Seed fixtures with raw SQL in the old shape. Do not use repositories or models: they evolve and break old tests.
3. Cover: the happy path, each edge case the migration claims to handle (NULLs, malformed JSON, missing keys, legacy shapes), idempotency (running twice does not double-apply), and every database engine the migration branches on.
4. Name tests after behavior ("backfills display_name from username"), not after SQL.
5. If a down exists, run up, down, up again and assert the schema is identical to after the first up.

## Verification

- Static checks report zero errors.
- The migration ran on a disposable copy of production-shaped data; duration noted.
- VALIDATION queries pass: no unexpected NULLs, duplicates or orphans; source and target counts match.
- Schema diff between the migrated database and the one built from the ORM/schema definition is empty (drift check, `references/araclar.md`).
- Tests pass, including the migration test and the up-down-up cycle where a down exists.
- The PR states: estimated lock/duration, downtime yes/no, reversible yes/no, and the expand-contract phase this migration is.

## Pitfalls

| Anti-pattern | Why it fails | Instead |
|---|---|---|
| Manual SQL on a shared database | No audit trail, unrepeatable | Migration file |
| Editing an applied migration | Drift, checksum errors | New migration |
| `NOT NULL` without default on a big table | Rewrite and long lock | Nullable, backfill, validated constraint |
| Inline `CREATE INDEX` on a big table | Blocks writes | `CONCURRENTLY` |
| Schema and data in one migration | Long transactions, hard to revert | Separate migrations |
| Dropping a column before removing its code | Runtime errors on the old version | Code first, drop next release |
| Development "reset" or "push" commands against a shared database | Can wipe data or skip migration files | Deploy-style command in CI (`references/araclar.md`) |
| Empty `down` to satisfy a rule | Looks reversible, is not | Explicit irreversible marker |
| Importing live models in a migration | Old migrations silently change meaning | Raw SQL and inline row types |
| Polymorphic `(type, id)` reference columns | No foreign key, no cascade, orphans by construction | One join table or nullable FK per target with a CHECK that exactly one is set |
| Dropping unused index in the same release it stops being used | No quick path back | Drop in a follow-up migration |

## Requirements

- The project's own migration tool (nothing else to install)
- Optional: the engine's dump tool (`pg_dump`, `mysqldump`, `sqlite3 .backup`) for pre-change backups, and a disposable test database or branch

## References

- `references/araclar.md`: detect the project's tool; per-tool commands, development-command traps, drift checks
- `references/ileri-desenler.md`: dual-write trigger blue-green table swap; engine or infrastructure change contract (plan, hash-bound approval, status and resume)
- `assets/migration-sablonu.sql`: UP, DOWN, VALIDATION, NOTES template
