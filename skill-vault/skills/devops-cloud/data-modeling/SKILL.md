---
name: data-modeling
description: "Design a data model from requirements: entities and relationships, ERD, normalization vs denormalization, multi-tenancy, polymorphic relations, SQL vs NoSQL choice. Veri modeli tasarla, varlık ilişki, normalizasyon, çok kiracılı şema, SQL mi NoSQL mi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Data modeling

Turn requirements into an engine-independent data model (entities, relationships, constraints, ERD) and record the design decisions with rationale. Engine-specific types, DDL and index syntax live in `sql-engine-patterns`; query tuning lives in `sql-query-writing-tuning`.

## When to use
- New schema from requirements, or a new feature that needs tables or collections.
- Schema evolution: normalizing a table, adding multi-tenancy, soft delete, audit trail, versioning.
- Choosing between SQL and NoSQL, or between tenancy isolation models.
- Restructuring because of a measured read or write problem.
- Producing or refreshing an ERD.

## When not to use
- Only tuning a slow query: use `sql-query-writing-tuning`.
- Only engine syntax, data types, config, backup: use `sql-engine-patterns`.
- Non-relational store design in depth (partition keys, TTL, eviction): start here for the decision, then use `nosql-engine-patterns`.
- You cannot change the data model or infrastructure and only need app-level feature design.

## Mode of operation
Recommendation mode. Do not edit files or run migrations unless the user explicitly asks. Record every decision as: choice, rationale, alternatives considered, trade-offs. Never assume the engine: if it is unclear, ask (a small app may be fine on SQLite, a multi-writer SaaS probably is not). Destructive changes on existing data need a backup and a rollback plan, validated on staging first.

## Steps
1. **Discover existing schema.** Glob and grep for migrations and ORM schema files (`**/migrations/**`, `schema.prisma`, `models.py`, `*.entity.ts`, `db/schema.rb`, `*.sql`). Read what exists before proposing anything.
2. **Classify the request:** greenfield design, schema evolution, technology selection, or performance-driven restructuring. The rest of the flow adapts.
3. **Gather access patterns and scale:** read/write ratio, top queries and filters, consistency needs, expected row counts and growth, latency targets, retention and compliance (PII, deletion rights). Ask for what cannot be inferred; state assumptions explicitly.
4. **Extract entities from the requirements.** Take nouns as entities, verbs as relationships, adjectives and rules as attributes and constraints. Example: "Users create projects, projects have tasks, tasks have labels and assignees, we need an audit trail" gives User, Project, Task, Label, TaskLabel (junction), TaskAssignment (junction), AuditLog. Name entities after business concepts, not screens.
5. **Map relationships and cardinality:**
   ```
   User 1--* Project        (owner)
   Project 1--* Task
   Task *--* Label          (via TaskLabel)
   Task *--* User           (via TaskAssignment)
   ```
6. **Add cross-cutting concerns** per table where relevant:
   - Tenancy: tenant key on every tenant-scoped table (see tenancy table below).
   - Soft delete: `deleted_at` timestamp instead of hard delete; index the "active only" path (partial index where the engine supports it).
   - Audit: `created_at`, `updated_at`, plus `created_by`, `updated_by` where accountability matters; a separate audit log (before/after JSON) for regulated domains.
   - Concurrency: integer `version` column for optimistic locking.
   - Table purpose: attach a short comment to each table describing why it exists.
7. **Normalize to 3NF**, then denormalize only for a measured read gain (see normalization section).
8. **Choose relationship patterns** (see patterns section), and state `ON DELETE` behavior for every foreign key.
9. **Decide keys and types at the design level:** surrogate key per table (integer identity for compact joins, UUID when IDs are generated client-side, exposed, or must be unguessable); natural keys such as email or slug are unique constraints, never primary keys. Keep ID types identical across related tables. Money is exact decimal, never float; timestamps carry a time zone and are stored in UTC; a numeric value is never stored in a text column; a status default is a realistic initial state, not a terminal one. Exact type names and DDL: `sql-engine-patterns`.
10. **Plan indexes from access patterns:** every foreign key, every frequent filter and sort column, composite order equality-first then range. Do not over-index; each index taxes writes.
11. **Produce the ERD** (Mermaid, see `references/erd.md`) and, if asked, the DDL and reversible migration (up and down).
12. **Write the decision record** and run the verification checklist.

## Normalization

| Form | Rule | Violation example |
|---|---|---|
| 1NF | Atomic values, no repeating groups | `product_ids = '1,2,3'` in one column |
| 2NF | 1NF + no partial dependency on part of a composite key | `customer_name` inside `order_items` |
| 3NF | 2NF + no transitive dependency | `country` derived from `postal_code` stored in `customers` |

Fix: move the repeating or dependent data into its own table and reference it.

**When to denormalize** (only after measuring, and record the choice):

| Situation | Strategy |
|---|---|
| Read-heavy reporting | Pre-computed aggregates, refreshed on a schedule or by events |
| Expensive joins on a hot path | Cached derived column (e.g. `item_count`, `total_amount`), kept correct in one place |
| Analytics dashboards | Materialized views |
| OLAP workloads | Star schema: fact table plus dimension tables |

OLTP (write-heavy, integrity-critical) stays normalized. Every denormalized value needs a documented owner that keeps it in sync.

## Relationship patterns

| Pattern | Design |
|---|---|
| One-to-many | FK on the "many" side, indexed |
| Many-to-many | Junction table with composite PK (or surrogate PK plus unique pair); put relationship attributes (e.g. `enrolled_at`) on it |
| Self-reference | Nullable parent FK (`manager_id`); for deep trees see `references/mimari-karar.md` |
| Polymorphic | Avoid a `(type, id)` column pair, see below |

### Avoid polymorphic `(type, id)` pairs
A column that points at different tables depending on a sibling type column cannot carry a foreign key. Consequences: no insert validation, no cascade or restrict on parent delete (application code must walk every table by hand), orphans possible by construction. Alternatives, in order of preference:
1. **Separate junction table per relation type**, each with a real FK; "all of them" becomes a UNION.
2. **One nullable FK per possible target plus a CHECK that exactly one is set:**
   ```sql
   CREATE TABLE comments (
     id BIGINT PRIMARY KEY,
     body TEXT NOT NULL,
     post_id  BIGINT REFERENCES posts(id),
     photo_id BIGINT REFERENCES photos(id),
     CHECK ((post_id IS NOT NULL AND photo_id IS NULL)
         OR (post_id IS NULL AND photo_id IS NOT NULL))
   );
   ```
3. **Supertype table:** hoist the targets into one `commentable` table with its own type column and point a single FK at it.
Use `(type, id)` only when you accept the loss of integrity and have a reason (e.g. an external system owns the targets); document it.

## ON DELETE decision (state it for every FK)

| Relationship | Action | Example |
|---|---|---|
| Child meaningless without parent | CASCADE | `order_items` to `orders` |
| Child should outlive parent (keep history) | SET NULL (column must be nullable) | `created_by` to `users` |
| Audit, statistics, history tables | NO ACTION or SET NULL | `audit_log` to `projects` |
| Reference must prevent accidental deletion | RESTRICT | `orders` to `customers` |

Watch cascade depth: long chains can lock many tables in a single delete. If the business needs the parent gone but history kept, prefer soft delete.

## Multi-tenancy

| Model | Isolation | Cost | Complexity | Fits |
|---|---|---|---|---|
| Shared tables with tenant key + row-level security | Medium | Low | Low | SaaS with a uniform schema, cost-sensitive |
| Schema per tenant | High | Medium | Medium | Regulated industries, per-tenant customization |
| Database per tenant | Highest | High | High | Large enterprise, strict data residency |

For the shared-table model: add `tenant_id` to every tenant-scoped table, lead composite indexes with it, enforce isolation in the database (RLS), and pass the request context through a transaction-local setting rather than string-building queries:
```sql
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON tasks
  USING (tenant_id = current_setting('app.current_tenant')::uuid);
-- per request, inside the transaction:
SELECT set_config('app.current_tenant', $1, true);
```
Test every policy with a non-superuser role: one positive case (own rows visible) and one negative case (other tenant's rows invisible). Syntax details per engine: `sql-engine-patterns`.

## SQL vs NoSQL
Access patterns decide, not fashion. Default to relational when data has relationships, integrity rules and ad-hoc queries; consider a document, key-value or wide-column store when access is a few well-known lookups at high scale or the shape is naturally a self-contained aggregate. Details and technology classes: `references/mimari-karar.md`; non-relational modeling: `references/nosql.md`.

Document stores, embed vs reference:

| Factor | Embed | Reference |
|---|---|---|
| Access pattern | Read together | Read separately |
| Relationship | 1:few | 1:many or many:many |
| Document size | Small, bounded | Growing without bound |
| Update frequency | Rare | Frequent |

## Output
For each design deliver: entity list with attributes and constraints, relationship table with cardinality and `ON DELETE`, index plan with the query each index serves, tenancy and deletion decisions, ERD, and the decision record (choice, rationale, alternatives, trade-offs). Add DDL and migrations only when asked.

## Verification
- [ ] Every table has a primary key.
- [ ] Every relationship has a foreign key (or a documented reason it does not).
- [ ] `ON DELETE` is stated for each FK.
- [ ] Indexes exist on all FKs and frequent filter/sort columns.
- [ ] Types match value semantics (exact decimal for money, UTC timestamps, numeric not text).
- [ ] NOT NULL on required fields; UNIQUE where business rules demand it.
- [ ] CHECK constraints for validation (non-negative amounts, valid status values).
- [ ] No polymorphic `(type, id)` pair without a documented reason.
- [ ] Soft-delete tables have an index for the "active" path.
- [ ] Tenant key and isolation tested with a non-superuser role (if multi-tenant).
- [ ] Any denormalized field has a named owner that keeps it in sync.
- [ ] Migration is reversible and was rehearsed on staging with production-like data.

## Pitfalls
- Designing from the UI instead of the domain.
- Using email, slug or another mutable value as a primary key.
- Adding NOT NULL to an existing populated table without default or backfill: add nullable, backfill, then constrain.
- Storing lists in one column (`'1,2,3'`) or dates as strings.
- Denormalizing before measuring, with no sync owner.
- Missing index on soft-delete filter, or on a tenant key.
- Mixing ID types (uuid vs varchar) for the same kind of ID across tables.
- Assuming the engine instead of asking.
- Over-wide ERDs: split diagrams past about 20 tables.

## References
- [references/nosql.md](references/nosql.md): query-first modeling, partition key, single-table design.
- [references/mimari-karar.md](references/mimari-karar.md): technology classes, scaling, consistency, hierarchical and temporal data.
- [references/erd.md](references/erd.md): Mermaid ERD rules and extraction.
