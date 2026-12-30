# Authorization: RBAC, ownership, BOLA and BOPLA

Broken object level authorization (BOLA) is the top API risk in the OWASP API Security Top 10 (2023); broken object property level authorization (BOPLA) covers excessive data exposure and mass assignment. Both are fixed by rules applied on every request, not by obscurity.

## Where checks live

| Layer | Checks | Example |
|---|---|---|
| Guard, middleware, route decorator | Authenticated? Has scope or permission for this operation type? | `requirePermission("invoices:update")` |
| Service layer | May this principal act on this object in this state? Ownership, tenant, workflow state | `invoice.tenant_id == principal.tenant_id && invoice.status == "draft"` |
| Data access | Query is scoped so other objects are unreachable | `WHERE id = $1 AND tenant_id = $2` |
| Database | RLS as the last line of defense | See multi-tenancy.md |

Default deny: an endpoint without an explicit rule is a test failure, not an open route.

## Permission model

Check permissions, map roles to permissions in one place:

```typescript
type Permission = "invoices:read" | "invoices:update" | "invoices:delete" | "users:manage";

const ROLE_PERMISSIONS: Record<string, readonly Permission[]> = {
  viewer: ["invoices:read"],
  editor: ["invoices:read", "invoices:update"],
  admin:  ["invoices:read", "invoices:update", "invoices:delete", "users:manage"],
};

export function can(roles: readonly string[], permission: Permission): boolean {
  return roles.some((role) => ROLE_PERMISSIONS[role]?.includes(permission) ?? false);
}

export function requirePermission(permission: Permission) {
  return (req, res, next) => {
    if (!req.principal) return res.status(401).json({ error: { code: "UNAUTHORIZED" } });
    if (!can(req.principal.roles, permission))
      return res.status(403).json({ error: { code: "FORBIDDEN" } });
    next();
  };
}
```

- Avoid `if (user.role === "admin")` scattered through business code.
- Wildcard permissions (`*`) are allowed only for audited break-glass roles.
- Roles are tenant-scoped in multi-tenant apps: a user can be admin in tenant A and viewer in tenant B. Resolve roles for the current tenant, not globally.
- Role and permission changes take effect on the next request: read them from the store (cached briefly) rather than trusting a long-lived token claim for privileged actions.

## Ownership-scoped access (BOLA)

Scope the lookup, then decide; do not fetch by ID and compare later in a different code path.

```sql
-- read
SELECT * FROM invoices WHERE id = $1 AND tenant_id = $2;
-- write: the scope is part of the statement, so a forged ID updates nothing
UPDATE invoices SET amount_cents = $3 WHERE id = $1 AND tenant_id = $2 AND status = 'draft';
```

```typescript
async function updateInvoice(principal: Principal, id: string, input: InvoiceUpdate) {
  const invoice = await repo.findOne({ id, tenantId: principal.tenantId }); // scoped
  if (!invoice) throw new NotFoundError("invoice", id);                     // 404, no existence leak
  if (!canEdit(principal, invoice)) throw new ForbiddenError();              // ownership / state rule
  return repo.update({ id, tenantId: principal.tenantId }, pickAllowed(input, EDITABLE_FIELDS));
}
```

Rules:

- Never trust identity or ownership fields from the client (`owner_id`, `tenant_id`, `user_id` in body or query). Derive them from the authenticated principal.
- Nested routes: resolve children through the parent. `/accounts/{accountId}/projects/{projectId}` loads the account within the caller's tenant, then the project with `account_id = accountId`. Frameworks offer "scoped bindings" or equivalent; the rule is framework independent.
- List endpoints: the tenant and visibility filter is applied by the repository, not by the caller's query string.
- Bulk endpoints: authorize each element, or scope the whole statement.
- Indirect references (exports, file downloads, signed URLs): check authorization when the URL is created, keep URLs short-lived, and include the tenant in the storage path.
- Admin-only actions still log who did what to whom.

## Property-level authorization (BOPLA)

Read side, response allow-list:

```typescript
const toInvoiceResponse = (i: Invoice) => ({
  id: i.id, number: i.number, amountCents: i.amountCents, status: i.status, createdAt: i.createdAt,
});  // no internal notes, cost price, password hashes, tokens, audit columns
```

Write side, input allow-list and protected fields:

| Field kind | Who may write |
|---|---|
| Business fields (`title`, `amount_cents`) | Users with the update permission |
| Workflow fields (`status`, `approved_by`) | Only through dedicated actions with their own checks |
| Identity and scope (`id`, `tenant_id`, `owner_id`, `created_by`) | Server only |
| Privilege (`role`, `is_admin`, `permissions`, `plan`) | Dedicated admin endpoints only |

- Validation layers should strip or reject unknown fields (`whitelist` plus `forbidNonWhitelisted`, `extra = "forbid"`, strong parameters, explicit `$fillable`).
- Different roles may see or edit different fields: build the DTO per role rather than filtering in the client.
- Run validation, serialization and error handling as global configuration, and reuse exactly that configuration in tests.

## Status code policy

| Situation | Status |
|---|---|
| No credential, invalid or expired credential | 401 (with `WWW-Authenticate` for bearer auth) |
| Authenticated, operation not permitted | 403 |
| Object outside the caller's tenant or visibility | 404 (do not confirm existence) |
| Object visible but action not allowed in its current state | 409 or 403, documented |
| Too many failed auth attempts | 429 with `Retry-After` |

## Auth endpoint rate limiting

- Separate, stricter limiter for login, token, password reset and MFA verification.
- Count failures only (successful requests do not consume the budget), keyed by account identifier and by client IP, in a shared store.
- Example: 5 failures per 15 minutes per account; a looser per-IP limit catches credential stuffing across accounts.
- Prefer progressive delay or challenge over hard account lockout, which attackers can use to lock out real users.
- Client IP comes from the socket or from a trusted proxy that overwrites the forwarded header, never from a raw `X-Forwarded-For`.

## Negative tests

Write these before the implementation (framework-neutral pseudocode; same shape in any test framework):

```text
test "user cannot update another user's post":
    alice, bob = create_user(), create_user()
    post = create_post(owner = bob)
    resp = as(alice).put("/posts/{post.id}", {title: "x"})
    assert resp.status in (403, 404)
    assert reload(post).title == post.title           # state unchanged

test "tenant A cannot read tenant B's invoice by ID":
    a, b = tenant_user("A"), tenant_user("B")
    inv = create_invoice(tenant = "B")
    assert as(a).get("/invoices/{inv.id}").status == 404

test "mass assignment is rejected":
    resp = as(viewer).patch("/me", {role: "admin", tenant_id: other_tenant})
    assert resp.status in (400, 422) or reload(viewer).role == "viewer"

test "protected route requires credentials" -> 401
test "protected route succeeds with a valid token" -> 2xx   # positive control
```

Cover every endpoint in a table-driven test: `(method, path, actor, expected_status)`, generated from the route list so new routes without rules fail the suite.
