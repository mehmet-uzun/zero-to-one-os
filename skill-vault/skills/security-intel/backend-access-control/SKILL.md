---
name: backend-access-control
description: "Use when implementing server-side authentication or authorization: passwords, sessions, JWT signing/validation, OAuth 2.1 + PKCE, refresh tokens, RBAC, BOLA, multi-tenant isolation, row-level security. TR: sunucuda kimlik doğrulama uygula, nesne düzeyi yetkilendirme, kiracı izolasyonu, RLS."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Backend access control

Answer "who is calling, what may they do, and on which tenant's data" end to end on the server: credentials and sessions, token signing and validation, OAuth flow choice, refresh-token lifecycle, role and object-level authorization, tenant isolation enforced in both the application and the database, and negative tests that prove every denial.

## When to use

- Adding or changing login, sessions, password storage, password reset or MFA in a backend.
- Issuing or validating JWTs, rotating signing keys, adding refresh tokens or logout-everywhere.
- Choosing an OAuth 2.1 / OIDC flow for a web app, SPA, mobile client or service-to-service call.
- Adding roles, permissions, ownership checks, or fixing a broken object level authorization (BOLA) or mass-assignment bug.
- Making an app multi-tenant: `tenant_id` columns, tenant-scoped queries, PostgreSQL row-level security (RLS), cross-tenant admin routes, tenant context in background jobs.

## When not to use

- A general secure-coding question about one snippet, or input validation unrelated to identity: use the secure-coding method.
- A threat model, security audit or pentest of a whole system: use the security cluster methods.
- Wiring an MCP server's or a third-party provider's OAuth: use the MCP connection or external API integration methods.
- Single-user tools with no shared data and no remote callers.

## Steps

1. **Discover before writing.** Find the existing auth middleware, token library, session store, role or permission tables, error envelope and any `tenant_id` column (grep for `authorization`, `Bearer`, `session`, `jwt`, `role`, `permission`, `tenant`). Extend the existing mechanism; never add a second, parallel auth path.
2. **Pick the access model** with this table and write the decision down (one line per row) before coding:

   | Caller | Default |
   |---|---|
   | Browser app on your own domain | Server-side session in an `HttpOnly; Secure; SameSite=Lax` cookie, CSRF protection on state-changing requests |
   | SPA, mobile or third-party client | OAuth 2.1 authorization code + PKCE (`S256` only) via an identity provider |
   | Service to service | Client credentials or mTLS; short-lived tokens |
   | Several services verify the same tokens | Asymmetric signing (ES256, EdDSA or RS256) published as a JWKS with `kid` |
   | One service issues and verifies | Sessions are simpler; if JWT, HS256 with a random secret of at least 256 bits |

   Never use the implicit grant or the resource-owner password grant.
3. **Store credentials correctly.** Hash passwords with argon2id (or bcrypt, cost 12 or more; mind its 72-byte input limit), never MD5 or SHA. Prefer a minimum length plus a breached-password check over composition rules. Return the same "invalid credentials" error and similar timing for unknown user and wrong password; registration and reset endpoints must not reveal whether an email exists. Details: [references/sessions-tokens.md](references/sessions-tokens.md).
4. **Validate tokens strictly.** Pin the accepted algorithms on the server (never read them from the token), reject `alg=none`, select keys only from your own key set by `kid`, ignore `jku`, `jwk` and `x5u` headers, and require `exp`, `iss`, `aud`, `sub` with at most 60 s clock leeway. Access tokens live 15 minutes or less. Keep access, refresh and ID tokens distinguishable (separate keys, `aud` or `typ`) so one cannot be replayed as another. Details and attack matrix: [references/jwt.md](references/jwt.md).
5. **Run a refresh-token lifecycle, not just an expiry.** Store refresh tokens hashed, rotate on every use, detect reuse of a rotated token and revoke the whole token family, support per-user "revoke all" (delete rows or bump a `token_version` counter checked on refresh). Browser clients keep tokens in `HttpOnly` cookies, never `localStorage`. See [references/sessions-tokens.md](references/sessions-tokens.md).
6. **Layer authorization.** Coarse rules (authenticated, role, scope) live in a guard or middleware; resource rules (ownership, tenant, state) live in the service layer next to data access. Deny by default. Check permissions (`invoices:update`), not role names, in business code. Apply the BOLA and BOPLA rules in [references/authorization.md](references/authorization.md):
   - every object lookup is scoped in the query (`WHERE id = $1 AND tenant_id = $2`), never fetch-then-trust a client-supplied ID;
   - nested routes resolve the child through the parent (`/accounts/{a}/projects/{p}` loads `p` only within `a`, and `a` only within the caller's tenant);
   - responses go through an explicit field allow-list (DTO or serializer), never a raw ORM entity;
   - write payloads go through an allow-list; `role`, `tenant_id`, `owner_id`, `is_admin` and similar are never mass-assignable.
7. **Isolate tenants in two layers** (shared schema with `tenant_id` is the default model; see [references/multi-tenancy.md](references/multi-tenancy.md)):
   - `tenant_id NOT NULL` on every tenant-scoped table, first column of composite indexes, part of every unique constraint;
   - the application derives the tenant from the authenticated principal (never from the request body) and checks membership when the tenant comes from a subdomain or path;
   - an ORM-level automatic scope as the first layer, RLS as the enforcement layer: `ENABLE` and `FORCE ROW LEVEL SECURITY`, `USING` and `WITH CHECK` policies, the app connecting as a non-owner role without `BYPASSRLS`;
   - tenant context set per transaction with `set_config('app.current_tenant_id', $1, true)` and cleared on every exit path;
   - a manifest classifying every table as global or tenant-scoped, enforced in CI by [scripts/check_tenant_migrations.py](scripts/check_tenant_migrations.py);
   - cross-tenant admin routes on a separate authentication (different issuer or audience) and a dedicated database role, audited.
8. **Protect auth endpoints.** Put login, token, reset and MFA endpoints behind a separate strict rate limit that counts failed attempts only (for example 5 failures per 15 minutes per account and per IP), in a shared store, returning 429 with `Retry-After`. Log security events (login failure, permission denial, refresh-token reuse, admin cross-tenant access) with user and tenant IDs but never passwords, tokens, session IDs or other secrets.
9. **Write the negative tests first, then make them pass.** For every protected endpoint cover the matrix in the Verification section, using the same global validation pipes, guards and error filters as production. Add at least three tenants and two users per tenant to seed data.

## Verification

Done means each row below has a passing automated test and you can paste the output:

| Case | Expected |
|---|---|
| No credential | 401 |
| Expired, tampered, wrong-issuer, wrong-audience, `alg=none` token | 401 |
| Valid token (positive control, proves the route works) | 2xx |
| User A reads, updates or deletes user B's object | 403 or 404 per your policy, and the row is unchanged |
| Tenant A reads or writes tenant B's object (by ID, nested route, list filter) | 404, and the row is unchanged |
| Role without the permission | 403 |
| Body contains `role`, `tenant_id`, `owner_id` | Rejected (400/422) or ignored; database confirms no change |
| Rotated refresh token presented again | 401 and the whole token family revoked |
| Query run with no tenant context set | Zero rows or an error, never all rows |

Commands:

```bash
# JWT verifier attack matrix against a strict reference verifier (needs PyJWT + cryptography)
python3 scripts/jwt_negative_tests.py selftest
# Signed attack fixtures for your own integration tests, made with a TEST key only
python3 scripts/jwt_negative_tests.py fixtures --alg ES256 --private-key test-keys/es256.pem \
  --iss https://auth.acme.test --aud acme-api --out build/jwt-fixtures.json
# Static check of one token's header and claims (stdlib only; token on stdin, never in argv)
printf '%s' "$TEST_TOKEN" | python3 scripts/jwt_negative_tests.py audit
# CI gate: every table classified, tenant tables carry tenant_id and forced RLS
python3 scripts/check_tenant_migrations.py --manifest tenancy.json --require-rls migrations/
python3 scripts/check_tenant_migrations.py --self-test
```

In the database, as the application role: `SELECT count(*) FROM <tenant_table>;` without tenant context must return 0 (or fail), and `SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = '<tenant_table>';` must return `t, t`.

## Pitfalls

- **Raw SQL bypasses ORM scoping.** Every raw query on a tenant table needs `WHERE tenant_id = $n` or must rely on RLS; this is why both layers exist.
- **Table owners bypass RLS** unless `FORCE ROW LEVEL SECURITY` is set; superusers and `BYPASSRLS` roles always bypass it. Do not let the app connect as the owner.
- **Stale tenant context in pooled connections.** `SET` without `LOCAL` leaks into the next request; use transaction-scoped `set_config(..., true)` and reset on cleanup. With a transaction-mode pooler, only transaction-scoped settings are safe.
- **Migrations under RLS.** Run migrations with a dedicated owner or `BYPASSRLS` role, never through the tenant-scoped application connection.
- **Trusting the subdomain or a header for tenant identity.** It selects a tenant; membership must still be checked against the authenticated user.
- **Sequential IDs** make enumeration trivial; use UUIDs for tenant-scoped resources (defense in depth, not a substitute for the scoped query).
- **Unique constraints without `tenant_id`** (`UNIQUE(slug)`) leak cross-tenant existence through conflict errors; use `UNIQUE(tenant_id, slug)`.
- **Background jobs without tenant context** either fail on RLS or, if run as a bypass role, touch every tenant. The job payload carries `tenant_id`; the worker sets it before any query and refuses to run without it.
- **Tokens in URLs.** Never redirect to the frontend with `?token=`; it leaks through logs, history and `Referer`. Use a cookie or a one-time code exchanged by the backend.
- **Decoding instead of verifying.** `jwt.decode` without signature verification (common for ID tokens in callback handlers) accepts forged identities. Verify signature, `iss`, `aud`, `exp` and `nonce`.
- **Skipping OAuth `state`.** The callback must compare `state` with the value stored before redirecting.
- **Client-side checks only.** Hidden buttons are not authorization; the server re-checks every request.
- **401 vs 403 confusion.** 401 means missing or invalid credentials; 403 means authenticated but not allowed. For objects the caller must not know about, 404 avoids confirming existence; pick one policy and apply it everywhere.
- **Global rate limits only.** One noisy tenant or one attacker exhausts everyone's quota; key limits by tenant and by account as well.

## Requirements

- No runtime dependency for the method itself. PostgreSQL-style RLS is optional; without database RLS, the application scope and the negative tests carry the whole guarantee.
- `scripts/jwt_negative_tests.py`: Python 3.9+; `selftest` and `fixtures` need `pip install "PyJWT>=2.8" cryptography`; `audit` is stdlib only. Use generated test keys, never production keys or real user tokens.
- `scripts/check_tenant_migrations.py`: Python 3.9+, stdlib only. It reads plain SQL migrations; for ORM migrations, emit SQL first (most migration tools have an offline or "script" mode) and point the checker at that output.

## References

- [references/jwt.md](references/jwt.md): algorithm choice, verification order, claims, attack table, key rotation, negative test pattern.
- [references/sessions-tokens.md](references/sessions-tokens.md): password storage, login flow, cookies and CSRF, refresh rotation and reuse detection, revocation, OAuth 2.1 flows with PKCE.
- [references/authorization.md](references/authorization.md): layering, RBAC and permissions, ownership-scoped queries, BOLA and BOPLA, status code policy, negative tests.
- [references/multi-tenancy.md](references/multi-tenancy.md): tenancy models, schema rules, RLS policies and roles, Supabase pitfalls, tenant context helpers, manifest and CI gate, admin bypass, jobs, deletion and export.
