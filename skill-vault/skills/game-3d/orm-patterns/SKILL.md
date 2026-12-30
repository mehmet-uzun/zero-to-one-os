---
name: orm-patterns
description: "Write or debug ORM data-layer code: N+1 queries, eager loading, select/include, bulk write pitfalls, ORM transactions and timeouts, client singleton, serverless connections. ORM ile veri katmanı, N+1 sorunu, ilişki yükleme, ORM hata ayıklama."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# ORM patterns

Write ORM data-layer code that issues the queries you intend, and debug the ones that surprise you. The core rules are ORM independent; per-ORM detail loads on demand from `references/`.

## When to use

- Writing repositories, services or resolvers that read or write through an ORM
- A list endpoint is slow, or the query log shows hundreds of near-identical SELECTs (N+1)
- Bulk update or delete returns the wrong thing, skips timestamps or wipes a table
- "Transaction already closed", timeouts, pool exhaustion, "too many connections"
- Setting up the ORM client in a long-running server or a serverless runtime

## When not to use

- Migration commands and schema rollout: use the `safe-schema-migrations` skill
- Building SQL from untrusted or dynamic input: use the `safe-dynamic-sql` skill
- Raw SQL tuning (EXPLAIN, index design) with no ORM involved

## Steps

1. Detect version and environment before applying any pattern. APIs and defaults differ across major versions.
   ```bash
   # pick what applies
   npx prisma --version; grep -m1 provider prisma/schema.prisma; ls prisma/migrations | head -3
   grep -E '"(drizzle-orm|typeorm|@prisma/client|kysely)"' package.json
   pip list 2>/dev/null | grep -iE "sqlalchemy|django|alembic"
   ls pom.xml build.gradle* 2>/dev/null && grep -rE "hibernate|exposed" pom.xml build.gradle* 2>/dev/null | head
   ```
   Open the matching file in `references/` (index below).
2. Reproduce with evidence, not guesses: turn on SQL logging (with bind parameters) and count the statements for the one operation.
3. Fix in three tiers and say which you applied: minimal (stop the bleeding, for example add the missing eager load), better (select only needed fields, correct the transaction shape), complete (restructure query, add index, add cache, change pool setup).
4. Write a test that pins the behavior (statement count, returned shape, rollback on error), then re-run the SQL log to confirm.
5. Report the before and after statement count or timing.

## Cross-ORM rules

**Loading and N+1**
- Never load a relation inside a loop over parent rows. Load before the loop with eager loading (join or separate `IN` query) or a batch lookup (`WHERE id IN (...)`). For GraphQL resolvers use the batching loader pattern.
- Eager loading by join multiplies rows on large one-to-many relations. For collections prefer a separate `IN` query strategy (for example `selectinload`-style) or measure both.
- On hot paths select only needed columns (select/projection/DTO query), not whole entities. Map entities to response DTOs: never return raw entities from an API, they leak internal fields.
- Add an index on every foreign key and every column used in `WHERE` or `ORDER BY`. ORMs often do not create FK indexes.
- Pagination: keyset (cursor) pagination for feeds and large tables, with a unique tiebreaker in the sort (`created_at DESC, id DESC`); fetch `limit + 1` to know whether a next page exists without a count query. Offset only when users must jump to arbitrary pages.

**Writes**
- Bulk update and bulk delete usually return a count, not records. If you need the rows, capture ids first, update, then fetch by id.
- Bulk writes usually bypass entity lifecycle hooks and auto-updated timestamp columns (`updatedAt`, `@UpdateDateColumn`, `onupdate`). Set the timestamp explicitly in the bulk statement.
- A bulk delete or update without a `where` hits every row. Make the filter mandatory in code review and in wrapper helpers.
- Soft delete: filter explicitly in every query (do not hide it in middleware that is hard to debug). Lookups that use a "unique-only" API cannot add a non-unique filter; use the "first or throw" form with the filter, otherwise soft-deleted rows are returned.
- Upsert on a unique key instead of find-then-insert (race condition).

**Transactions**
- Choose the form: independent operations go in a batch/array transaction (one round trip); steps that depend on earlier results use the interactive/callback form.
- Inside an interactive transaction use only the transaction-scoped client, never the outer one.
- No external calls (email, HTTP, queues) inside a transaction. Interactive transactions have a default timeout (5 seconds in some ORMs) and long transactions hold locks. Raise the timeout only for genuine bulk work.
- Lock rows in a consistent order across code paths; on a deadlock or serialization failure roll back and retry the whole transaction with a bounded retry budget.
- Keep transactions short; mark read-only paths as read-only where the ORM supports it.

**Client and connections**
- One client or engine per process: each instance opens its own connection pool. In dev with hot reload, keep it on `globalThis` (or the framework's equivalent) so reloads do not create new pools.
- Serverless and edge: cap the pool per instance (often 1) and put an external pooler in front of the database; set pool parameters in the connection URL or driver options, not by string concatenation onto a URL that already has query parameters. Never create a connection per request.
- Disconnect cleanly on shutdown.

**Errors**
- Catch the ORM's known error codes (unique violation, not found, foreign key violation) at the service boundary and translate to domain errors. Never expose raw ORM messages to API consumers.

**Raw SQL escape hatch**
- Always use the ORM's parameterized raw API (tagged template with bind parameters, named parameters, `text(...)` with a dict). Never concatenate input into SQL. Identifiers cannot be parameterized: allow-list them (see `safe-dynamic-sql`).

**Schema and migrations**
- Production uses versioned migrations, never automatic DDL, "push" or auto-sync. Never use a development migration command against a shared database (`safe-schema-migrations`).

**Testing**
- Assert query count and shape: enable SQL and bind-parameter logging in tests, or use the ORM's query-event hook, and fail on unexpected statement counts.
- Test against the real engine in a container when behavior depends on it (locking, JSON, upsert); an in-memory substitute is fine for pure repository mapping tests.

## Verification

- SQL log for the target operation shows the expected number of statements (no per-row repeats).
- The new test fails on the old code and passes on the new.
- Bulk writes: a test asserts the count and the timestamp column.
- Transaction code: a test forces an error mid-way and asserts nothing was persisted.
- Version and environment you detected are stated in the report.

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Result of a bulk update is `{count: n}`, indexing it gives undefined | Bulk API returns a count | Fetch ids first, fetch rows after |
| `updated_at` unchanged after bulk update | Hooks skipped | Set it explicitly |
| "Transaction already closed" | Slow work or external call inside, default timeout hit | Move work out, or raise timeout deliberately |
| Table emptied | Bulk delete without `where` | Required filter, review gate |
| Soft-deleted row returned | Unique-lookup API cannot include `deleted_at IS NULL` | First-or-throw with explicit filter |
| Connection exhaustion on deploy | Client per request or pool too large per instance | Singleton, per-instance cap, external pooler |
| Pagination skips or repeats rows | Sort without a unique tiebreaker | Add `id` as secondary sort |
| Eager load makes the query slower | Join row explosion on large collections | Separate `IN` strategy, or select fewer fields |

## References

Open only the file for the ORM in use:

- `references/ts-schema-file-orm.md`: schema-file TypeScript ORM (Prisma-style): IDs, include/select, singleton, adapters, error codes, tuning
- `references/ts-sql-like-orm.md`: SQL-like TypeScript ORM (Drizzle-style): relational queries, prepared statements, batch
- `references/ts-decorator-orm.md`: decorator-based TypeScript ORM (TypeORM-style): relations, query builder, repository
- `references/python-orm.md`: Python ORMs (SQLAlchemy-style sessions and loader strategies, Django ORM)
- `references/jvm-jpa.md`: JVM standard ORM (JPA/Hibernate): fetch strategies, projections, transactions, pooling
- `references/jvm-dsl-dao.md`: JVM DSL/DAO ORM (Exposed-style): DSL and DAO, suspend transactions, LIKE escaping, JSON columns
