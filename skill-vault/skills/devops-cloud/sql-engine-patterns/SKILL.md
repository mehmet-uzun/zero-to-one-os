---
name: sql-engine-patterns
description: "Engine-specific rules for PostgreSQL, MySQL/MariaDB, SQLite: data types, DDL, index types, constraints, partitioning, RLS, JSONB, pooling, replicas, config, backup. Motora özgü veri tipi, indeks türü, bölümleme, bağlantı havuzu, yedek."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# SQL engine patterns

Correct syntax, types and configuration for the engine you are actually on. This file is a router: detect the engine and version, check the dialect table, then open only the reference you need. Engine-independent design (entities, normalization, tenancy choices) is in `data-modeling`; query writing and plan reading is in `sql-query-writing-tuning`.

## When to use
- Writing DDL, choosing column types, keys, constraints, index types for a named engine.
- Partitioning, row-level security, JSONB or JSON columns, full-text search.
- Connection pooling, replicas, timeouts, server configuration, least-privilege roles.
- Backup and restore commands; porting SQL between engines.
- Reviewing a schema or migration for engine-specific traps.

## When not to use
- Entities, relationships, normalization or tenancy model: `data-modeling`.
- Slow query analysis, rewrites, EXPLAIN reading: `sql-query-writing-tuning` (catalog diagnostics for PostgreSQL are here in `references/postgresql-tani.md`).
- Non-relational stores: `nosql-engine-patterns`.

## Steps
1. **Detect engine and version.** Never assume.
   ```sql
   SELECT version();                      -- PostgreSQL
   SELECT VERSION();                      -- MySQL / MariaDB
   SHOW VARIABLES LIKE 'version_comment'; -- tells MySQL from MariaDB
   SELECT sqlite_version();               -- SQLite
   ```
   Also check the migration tool or ORM config for the declared engine. If the user has not said and the repo does not show it, ask.
2. **Check the dialect table** below for the construct you need; many "works everywhere" assumptions are wrong.
3. **Open the matching reference** (one engine at a time):
   - PostgreSQL rules, traps, types to avoid, constraints, index types, partitioning: [references/postgresql.md](references/postgresql.md)
   - PostgreSQL type catalog, workload patterns, extensions, JSONB indexing: [references/postgresql-ayrinti.md](references/postgresql-ayrinti.md)
   - PostgreSQL diagnostics, timeouts, pooling, RLS performance: [references/postgresql-tani.md](references/postgresql-tani.md)
   - MySQL and MariaDB: [references/mysql-mariadb.md](references/mysql-mariadb.md)
   - SQLite and cross-engine differences: [references/sqlite.md](references/sqlite.md)
4. **Write rules as wrong/right pairs** when you report: show the incorrect form, the correct form, and the effect.
5. **Destructive DDL** (drop, type change, rewrite) on production needs a verified backup and a rollback plan, and a rehearsal on staging first.
6. **Verify** on the real engine version: run the DDL in a transaction where the engine supports transactional DDL (PostgreSQL, SQLite) and roll back, or on a disposable copy.

## Dialect differences

| Feature | PostgreSQL | MySQL / MariaDB | SQLite |
|---|---|---|---|
| Upsert | `ON CONFLICT (cols) DO UPDATE SET c = EXCLUDED.c` | `ON DUPLICATE KEY UPDATE` (MySQL row alias `AS new`; MariaDB and mixed fleets `VALUES(col)`) | `ON CONFLICT DO UPDATE` (same as PostgreSQL) |
| Insert-or-ignore | `ON CONFLICT DO NOTHING` | `INSERT IGNORE` or `ON DUPLICATE KEY UPDATE col = col` | `ON CONFLICT DO NOTHING` (`INSERT OR REPLACE` overwrites: different meaning) |
| Boolean | native `BOOLEAN` | `TINYINT(1)` / `BOOLEAN` alias | integer 0/1 |
| Auto id | `GENERATED ALWAYS AS IDENTITY` | `AUTO_INCREMENT` | `INTEGER PRIMARY KEY` |
| JSON | `JSONB` (indexable) | `JSON` + generated column index | JSON functions on text |
| Arrays | native | none | none |
| Recursive CTE | yes | 8.0+ (MariaDB 10.2+) | 3.8.3+ |
| Window functions | yes | 8.0+ (MariaDB 10.2+) | 3.25+ |
| Full-text | `tsvector` + GIN | `FULLTEXT` index, `MATCH ... AGAINST` | FTS5 extension |
| Pagination | `LIMIT n OFFSET m` | `LIMIT n OFFSET m` | `LIMIT n OFFSET m` |
| Transactional DDL | yes | no (implicit commit) | yes |
| `varchar(n)` length | enforced | enforced | not enforced |
| Time with zone | `timestamptz` | none (store UTC in `DATETIME`/`TIMESTAMP`) | none (store ISO text or integer) |
| Row-level security | yes | no | no |

SQL Server uses `MERGE` for upserts, `IDENTITY`, `BIT`, and `OFFSET m ROWS FETCH NEXT n ROWS ONLY`; confirm syntax against its documentation when it is the target.

## Introspection queries

```sql
-- PostgreSQL: columns, foreign keys
SELECT table_name, column_name, data_type, is_nullable, column_default
FROM information_schema.columns WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;

SELECT tc.table_name, kcu.column_name,
       ccu.table_name AS foreign_table, ccu.column_name AS foreign_column
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
JOIN information_schema.constraint_column_usage ccu ON tc.constraint_name = ccu.constraint_name
WHERE tc.constraint_type = 'FOREIGN KEY';

-- MySQL: table sizes
SELECT table_name, table_rows,
       ROUND(data_length/1024/1024, 2) AS data_mb, ROUND(index_length/1024/1024, 2) AS index_mb
FROM information_schema.tables WHERE table_schema = DATABASE() ORDER BY data_length DESC;

-- SQLite: schema dump
SELECT name, sql FROM sqlite_master WHERE type = 'table' ORDER BY name;
```

## Backup and restore

| Engine | Backup | Restore |
|---|---|---|
| PostgreSQL | `pg_dump -Fc --no-owner dbname > backup.dump` | `pg_restore -d dbname --clean --no-owner backup.dump` |
| PostgreSQL PITR | continuous WAL archiving | `restore_command` plus recovery target |
| MySQL / MariaDB | `mysqldump --single-transaction --routines --triggers dbname > backup.sql` | `mysql dbname < backup.sql` |
| MySQL PITR | binary log | `mysqlbinlog --start-datetime="..." binlog.000001 \| mysql` |
| SQLite | `sqlite3 dbname ".backup backup.db"` (safe with concurrent readers) | copy the backup file into place |

Rules: a backup that has never been restored is not a backup, so restore into a scratch instance on a schedule and check row counts. Automate backups (cron or a systemd timer). Keep an offsite copy and a retention policy (for example daily for 7 days, weekly for 4 weeks, monthly for 12 months). Monitor backup size and duration; a sudden change is a signal. Keep credentials in a secret manager or environment variables, never in scripts.

## Verification
- [ ] Engine and version were detected, not assumed.
- [ ] Every construct used appears valid for that engine and version (dialect table).
- [ ] DDL ran on a disposable copy or inside a rolled-back transaction.
- [ ] Every foreign key has an index where the engine does not create one (PostgreSQL does not).
- [ ] Destructive changes have a verified backup and rollback step.
- [ ] Any RLS policy has a positive and a negative test with a non-superuser role.
- [ ] Pool timeouts sit below server timeouts; credentials are not in code.

## Pitfalls
- Applying PostgreSQL advice to MySQL or the reverse (types, upsert, DDL transactionality).
- `VALUES(col)` in MySQL upsert is deprecated there but required on MariaDB: check which one you have.
- Assuming `varchar(n)` is enforced in SQLite.
- Treating configuration snippets as presets: size memory, connections and durability from workload, hardware and recovery objectives.
- Running `EXPLAIN ANALYZE` on a production write statement: it executes the statement.

## References
- [references/postgresql.md](references/postgresql.md)
- [references/postgresql-ayrinti.md](references/postgresql-ayrinti.md)
- [references/postgresql-tani.md](references/postgresql-tani.md)
- [references/mysql-mariadb.md](references/mysql-mariadb.md)
- [references/sqlite.md](references/sqlite.md)
