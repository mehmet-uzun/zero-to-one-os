# Multi-tenant isolation

Two independent layers: the application scopes every query by tenant, and the database refuses cross-tenant rows even when the application forgets. SQL below uses PostgreSQL syntax; other databases need an equivalent policy feature or must rely on the application layer plus tests.

## Choose the tenancy model

| Model | Use when | Cost |
|---|---|---|
| Shared schema, `tenant_id` column (default) | Most SaaS apps, many small and medium tenants | Discipline on every table and query; RLS recommended |
| Schema per tenant | Strong per-tenant customization, moderate tenant count | Migrations run N times; connection pools multiply; needs a pooler |
| Database per tenant | Data residency or regulatory isolation, very large tenants | Highest operational cost; per-tenant backups, migrations, monitoring |

## Schema rules

1. A `tenants` table is the root: `id uuid`, `slug` (subdomain or path routing), `plan_id`, `created_at`, `deleted_at`.
2. Every tenant-scoped table has `tenant_id uuid NOT NULL REFERENCES tenants(id)`.
3. `tenant_id` is the first column of composite indexes: `(tenant_id, created_at)` serves "all rows of tenant X by date"; `(created_at, tenant_id)` does not.
4. Unique constraints include the tenant: `UNIQUE (tenant_id, slug)`.
5. Foreign keys between tenant tables include the tenant where possible (`FOREIGN KEY (tenant_id, project_id) REFERENCES projects (tenant_id, id)`) so a row cannot point into another tenant.
6. UUID primary keys for tenant-scoped resources.
7. Tables shared across tenants for reading (marketplace listings) use `owner_tenant_id` and their own policies.
8. Every table appears in exactly one list of the tenancy manifest (below).

## Row-level security

```sql
-- Helper: unset or empty context becomes NULL, so policies match nothing (fail closed).
CREATE FUNCTION app_tenant() RETURNS uuid LANGUAGE sql STABLE AS
$$ SELECT NULLIF(current_setting('app.current_tenant_id', true), '')::uuid $$;

ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects FORCE ROW LEVEL SECURITY;      -- applies to the table owner too

CREATE POLICY tenant_isolation ON projects
  USING (tenant_id = app_tenant())                  -- which rows are visible / updatable / deletable
  WITH CHECK (tenant_id = app_tenant());            -- which rows may be inserted or updated into

-- Shared-read, owner-write table
ALTER TABLE listings ENABLE ROW LEVEL SECURITY;
ALTER TABLE listings FORCE ROW LEVEL SECURITY;
CREATE POLICY listings_read   ON listings FOR SELECT USING (true);
CREATE POLICY listings_insert ON listings FOR INSERT WITH CHECK (owner_tenant_id = app_tenant());
CREATE POLICY listings_update ON listings FOR UPDATE USING (owner_tenant_id = app_tenant())
                                                    WITH CHECK (owner_tenant_id = app_tenant());
CREATE POLICY listings_delete ON listings FOR DELETE USING (owner_tenant_id = app_tenant());
```

Roles:

| Role | Purpose | Attributes |
|---|---|---|
| Migration owner | Owns tables, runs migrations | Used only by the migration job |
| Application role | Runtime DML | Not the owner, no `BYPASSRLS`, no superuser, granted only `SELECT/INSERT/UPDATE/DELETE` |
| Admin reporting role | Cross-tenant admin queries | `BYPASSRLS`, separate credentials and connection pool, used only by admin routes |

Do not let the application role `SET ROLE` into the bypass role: a single injection would then escalate to all tenants. Give admin routes their own connection.

## Supabase pitfalls

With the Supabase Data API the client reaches the tables directly, so the policies are the only server-side check. The identity comes from `auth.uid()` or a server-controlled claim instead of `app_tenant()`. `auth.uid()` is null without a signed-in user: scope policies `TO authenticated` and never add an `OR auth.uid() IS NULL` branch.

| Pitfall | Do instead | Negative test |
|---|---|---|
| A policy trusts `user_metadata` (`raw_user_meta_data`): the signed-in user can change it with `supabase.auth.updateUser()` | Keep roles and tenant IDs in `raw_app_meta_data` or a membership table | User A writes tenant B or `role: admin` into their own metadata, refreshes the session, still sees no tenant B rows |
| A view bypasses RLS: by default the base tables are checked with the view owner's rights | `CREATE VIEW ... WITH (security_invoker = true)` (PostgreSQL 15+); on older versions revoke `anon` and `authenticated` or move the view to an unexposed schema | User A and `anon` query the view, not the table, and get no row of user B |
| An `UPDATE` policy without a matching `SELECT` policy: rows are silently skipped, no error | Write the `SELECT` policy too; give `UPDATE` both `USING` and `WITH CHECK` | Owner's update changes exactly 1 row; user A's update of B's row changes 0; changing `user_id` or `tenant_id` to B raises an error |
| A `SECURITY DEFINER` function in an exposed schema such as `public`: callable through the API with its owner's rights | Prefer `SECURITY INVOKER`; otherwise use an unexposed schema, `SET search_path = ''`, qualified names, and revoke `EXECUTE` from `PUBLIC` and the API roles that must not call it | `anon` and user A call it over RPC with B's ID and get an error or no rows |

The `service_role` or secret key skips RLS, so it stays on the server; the `production-readiness-audit` scan checks this (DB-08) and that every table has RLS (DB-07). Run the negative tests with the public key and real user sessions, never with the service key or the SQL editor's owner role.

A materialized view applies no RLS and has no `security_invoker` option: keep it in an unexposed schema or revoke `SELECT` from `anon` and `authenticated`.

Catalog test for views, materialized views and functions:

```sql
SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind IN ('v', 'm')
  AND NOT EXISTS (SELECT 1 FROM pg_options_to_table(c.reloptions) o
                  WHERE o.option_name = 'security_invoker' AND o.option_value::boolean)
UNION ALL
SELECT p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'public' AND p.prosecdef;
-- expect zero rows, or a reviewed allowlist
```

Sources: Supabase docs "Row Level Security" and "Database Functions"; PostgreSQL docs `CREATE POLICY` and `CREATE VIEW`.

## Tenant context per unit of work

The tenant comes from the authenticated principal. If the request also names a tenant (subdomain `acme.app.example`, path `/org/acme`), map it to an ID (cache the lookup for about 60 s) and verify the user is a member of that tenant before using it.

Set the context inside the transaction with `set_config(name, value, true)`; `SET LOCAL` cannot take bind parameters.

TypeScript (`pg`):

```typescript
import { Pool, PoolClient } from "pg";

export async function withTenant<T>(pool: Pool, tenantId: string,
                                    fn: (db: PoolClient) => Promise<T>): Promise<T> {
  const client = await pool.connect();
  let broken = false;
  try {
    await client.query("BEGIN");
    await client.query("SELECT set_config('app.current_tenant_id', $1, true)", [tenantId]);
    const result = await fn(client);
    await client.query("COMMIT");
    return result;
  } catch (err) {
    await client.query("ROLLBACK").catch(() => { broken = true; });
    throw err;
  } finally {
    client.release(broken);   // destroy the connection if rollback failed
  }
}
```

Python (`asyncpg`):

```python
async def with_tenant(pool, tenant_id, fn):
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("SELECT set_config('app.current_tenant_id', $1, true)", str(tenant_id))
            return await fn(conn)
```

Because the setting is transaction-local it disappears at `COMMIT` or `ROLLBACK`, so a pooled connection cannot carry it into the next request. Never use session-level `SET app.current_tenant_id` with a pool. With a transaction-mode connection pooler, transaction-local settings are the only safe kind.

## Application-level scoping

- Install one automatic tenant filter in the data layer (global query filters, client extensions, custom managers or a base repository) so developers cannot forget it: reads get `tenant_id = :current`, inserts get `tenant_id` set from context, updates and deletes are filtered.
- Lookups by unique ID go through the scoped path too; a "find by primary key" helper that skips the filter is a BOLA hole.
- Raw SQL is not covered by ORM filters: require `tenant_id` in the `WHERE` clause and rely on RLS.
- Caches, search indexes, file storage paths and message topics carry the tenant in their keys (`t:{tenant_id}:invoice:{id}`).

## Tenancy manifest and CI gate

```json
{
  "tenant_column": "tenant_id",
  "global": ["tenants", "plans", "feature_flags", "schema_migrations"],
  "tenant": ["projects", "invoices", "invoice_lines", "memberships"]
}
```

The same manifest drives the ORM filter's exclusion list, the data-export job and the CI check:

```bash
python3 scripts/check_tenant_migrations.py --manifest tenancy.json --require-rls migrations/
```

It fails when a migration creates a table that is in neither list, a tenant table lacks the tenant column, or (with `--require-rls`) a tenant table lacks `ENABLE` and `FORCE ROW LEVEL SECURITY`. Partitions inherit their parent's classification; temporary tables are ignored.

## Background jobs and events

- Job payloads and events carry `tenant_id` (and the acting user ID) explicitly.
- The worker sets the tenant context with the same `withTenant` helper before touching data and refuses (fails the job, no retry) when the payload has no tenant.
- Cron-style jobs that process every tenant iterate tenants and open one tenant context per iteration; they do not run as the bypass role.

## Admin and cross-tenant routes

- Separate authentication: different issuer or audience, or a dedicated admin identity provider; tenant user tokens must not work there.
- Separate database role and pool (above), read-only where possible.
- Every cross-tenant access is logged with the admin identity, target tenant and reason.

## Quotas and limits

Rate limits and quotas are per tenant (key `ratelimit:{tenant_id}:{endpoint}` in a shared store) in addition to per user, so one tenant cannot exhaust capacity for others.

## Provisioning, deletion and export

- Provisioning in one transaction: tenant row, default roles and settings, founding membership. Partial provisioning must not leave orphans.
- Deletion: soft-delete (`deleted_at`), revoke all sessions and tokens, then delete data in batches from a background job; cascading one huge `DELETE` times out.
- Export (data portability requests): iterate the manifest's tenant tables so newly added tables are never missed.

## Testing

- Seed at least three tenants with at least two users each. One tenant hides every leak; two tenants hide one-directional leaks.
- For every endpoint and every repository method: tenant A cannot read, list, update or delete tenant B's rows, including through nested routes, filters, search, exports and file URLs.
- Database-level test as the application role: no tenant context returns zero rows; context A cannot insert a row with tenant B (`WITH CHECK` violation).
- Catalog test: every tenant table has `relrowsecurity` and `relforcerowsecurity` set:

```sql
SELECT c.relname
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
  AND c.relname = ANY ($1)                       -- tenant tables from the manifest
  AND NOT (c.relrowsecurity AND c.relforcerowsecurity);
-- expect zero rows
```
