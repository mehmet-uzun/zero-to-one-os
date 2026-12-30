# Migration tools: detection, commands, traps

## Detect the project's tool first

```bash
ls prisma/schema.prisma prisma/migrations drizzle.config.* kysely.config.* 2>/dev/null
ls alembic.ini alembic/ manage.py db/migrate migrations/ src/migrations 2>/dev/null
ls flyway.conf db/migration liquibase.properties 2>/dev/null
grep -lE "typeorm|knex|sequelize|golang-migrate|goose|diesel|sqlx" package.json go.mod Cargo.toml requirements*.txt pyproject.toml 2>/dev/null
```

Use the tool you find. Add a schema-diff tool only when the project has no migration system at all.

When you generate a migration, summarize it in a fixed format so a reviewer can scan it:

```
Migration: <YYYYMMDDHHMMSS>_<description>
Tool: <tool>
Up:   <change>
Down: <reverse change, or "irreversible: <why>">
Data migration required: yes/no
Dry run: <command and result, or "not supported">
```

## Rules that hold for every tool

- Timestamps or sequence numbers must be strictly greater than every existing migration. A lower value runs out of order on databases that already applied later ones. Use the tool's generator.
- "Create from model diff" commands are drafts. Read the SQL they produce; they cannot express concurrent indexes, batched backfills or NOT VALID constraints.
- Development convenience commands (reset, push, auto-sync, "dev" mode) can drop data or skip migration files. Never point them at a shared, staging or production database.
- Deploy-style commands (apply only what is pending) are what CI runs.

## Schema-file TypeScript ORM (Prisma-style)

```bash
npx prisma migrate dev --name add_user_avatar      # LOCAL ONLY: creates and applies; on drift may offer to reset the database
npx prisma migrate dev --create-only --name add_email_index   # create the file, edit SQL by hand, apply later
npx prisma migrate deploy                          # CI and shared environments: applies pending only
npx prisma migrate status                          # pending/failed/diverged
npx prisma validate && npx prisma format
```

- A drift prompt from `migrate dev` that offers a reset means the database diverged from the migration history. On a shared database, stop and investigate; do not accept the reset.
- Drift check without touching data (shadow database required):
  ```bash
  npx prisma migrate diff \
    --from-migrations ./prisma/migrations \
    --to-schema-datamodel ./prisma/schema.prisma \
    --shadow-database-url "$SHADOW_DATABASE_URL"
  ```
  Live-versus-schema diff: `--from-schema-datasource` with `--to-schema-datamodel`.
- Editing an applied migration file changes its checksum and fails every environment that ran the original with a checksum mismatch. Create a new migration.
- Failed migration left the history dirty: after repairing the database by hand, mark it with `npx prisma migrate resolve --applied "<name>"` or `--rolled-back "<name>"`. Do not delete rows from the history table.
- Team conflict (two branches added migrations): rebase, regenerate the later one, never reorder applied files. To shrink a long history, create a baseline migration and mark it applied with `resolve --applied` on existing databases.
- Concurrent indexes and backfills: `--create-only`, then write `CREATE INDEX CONCURRENTLY IF NOT EXISTS ...` by hand. The generator cannot emit it.
- `NOT NULL` or a rename on an existing column is a multi-step migration (add nullable, deploy, backfill, then constrain), not one generated diff.

## SQL-like TypeScript ORM (Drizzle-style)

```bash
npx drizzle-kit generate   # SQL files from schema diff
npx drizzle-kit migrate    # apply pending (CI, production)
npx drizzle-kit push       # writes schema straight to the database: development only, never production
```

Production uses `generate` plus `migrate`. `push` skips migration files and can drop columns to match the schema.

## Query-builder TypeScript (Kysely-style)

```bash
kysely init
kysely migrate make add_user_avatar
kysely migrate latest
kysely migrate down        # development
kysely migrate list
```

Type migration functions as `Kysely<any>`, never the typed database interface: migrations are frozen in time. Do not enable unordered-migration options outside development; they disable the ordering check and cause drift. Use `text` and `timestamptz`, and `generated always as identity` or `uuid` keys rather than legacy `serial`/`timestamp` in new tables.

## Decorator-based TypeScript ORM (TypeORM-style)

```bash
npx typeorm migration:generate -d data-source.ts -n AddPostsTable
npx typeorm migration:create -n CustomMigration
npx typeorm migration:run -d data-source.ts
npx typeorm migration:revert -d data-source.ts   # runs down() through the tool; do not edit the history table
```

Turn schema auto-sync off outside local development. Use migration context helpers for identifier escaping rather than hand-written prefixes; avoid importing entity classes as values inside migrations, because later entity refactors silently change the meaning of old migrations.

## Python

Django:
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py showmigrations
python manage.py makemigrations --empty app_name -n description   # for RunSQL / RunPython
```
- Data migration: use `RunPython(forward, reverse)` with `apps.get_model(...)` (historical models), batch with `bulk_update(batch, fields, batch_size=...)`, and give a real reverse or `migrations.RunPython.noop` only when doing nothing is a correct reverse.
- Remove a field from the model without dropping the column yet: `SeparateDatabaseAndState(state_operations=[RemoveField(...)], database_operations=[])`, then drop the column in a later migration.
- Concurrent indexes: `atomic = False` on the migration plus `AddIndexConcurrently` (PostgreSQL).

Alembic (SQLAlchemy):
```bash
alembic revision --autogenerate -m "add posts table"   # draft; review it
alembic upgrade head
alembic downgrade -1
alembic current
```
Autogenerate misses some changes (server defaults, some constraint changes, data); read the file. Concurrent index: `with op.get_context().autocommit_block(): op.create_index(..., postgresql_concurrently=True)`.

## Go and SQL-file runners

```bash
migrate create -ext sql -dir migrations -seq add_user_avatar
migrate -path migrations -database "$DATABASE_URL" up
migrate -path migrations -database "$DATABASE_URL" down 1      # development
migrate -path migrations -database "$DATABASE_URL" force VERSION   # clears a dirty flag after you repaired the database by hand
```
```sql
-- 000003_add_user_avatar.up.sql
ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_url text;
-- 000003_add_user_avatar.down.sql
ALTER TABLE users DROP COLUMN IF EXISTS avatar_url;
```
Put `CREATE INDEX CONCURRENTLY` in its own file: runners that wrap a file in a transaction reject it. Versioned SQL runners (Flyway, Liquibase, goose, sqlx) follow the same rule: versioned, immutable, one change per file, `repair`/`force` only after the database state was fixed deliberately.

## JVM

Use Flyway or Liquibase. Never rely on the ORM's automatic DDL (`ddl-auto=update` and similar) in production. Keep migrations idempotent and additive; do not drop columns without the two-release plan. Run integration tests against a container of the real engine.

## Disposable copies for rehearsal

Run a migration first on a disposable copy: a restored dump, a throwaway database created for the purpose, or a provider's database branch if the project already uses one. Apply to the real environment through the PR and CI, not from an assistant session. Provider-specific APIs and keys are out of scope here; use the provider's own documentation.
