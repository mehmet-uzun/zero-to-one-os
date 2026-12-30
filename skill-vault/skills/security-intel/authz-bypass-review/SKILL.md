---
name: authz-bypass-review
description: "Review existing code for authorization bypass: IDOR, cross-tenant access, missing object scoping. Türkçe: yetki atlatma, IDOR, kiracılar arası erişim, nesne yetkisi denetimi, başkasının kaynağına erişim."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Authorization bypass review

Audit an existing multi-user or multi-tenant codebase for paths where one user, role or tenant can read or change another's resources. Extract the codebase's own authorization model first, then trace for bypasses, and report only the ones you can confirm.

## When to use

- A review request about IDOR, broken object-level authorization, tenant isolation, privilege escalation or "can user A reach user B's data".
- Reviewing a PR or module that adds endpoints, serializers, queries, jobs or webhooks over tenant-owned data.
- Before an audit or release of an API with roles, organizations, workspaces or per-user resources.

## When not to use

| The user wants | Use instead |
|---|---|
| Authentication or authorization designed and built (sessions, JWT, RBAC schema) | `backend-access-control` |
| Secure-by-default rules while writing code | `secure-coding` |
| A threat model of a design, before code exists | `threat-model` |
| Broad vulnerability hunt (injection, XSS, SSRF, ...) across a repo | `security-scan` workflow |
| Testing a live application, with written authorization | `authorized-dynamic-testing` |
| Leaked keys or tokens | `secrets-management` |

## Steps

1. Scope: list the resource types owned by a user, org or tenant (models, files, jobs, API keys, invoices). Note the framework; load [references/framework-patterns.md](references/framework-patterns.md) for the matching idioms.
2. Extract the authorization model before hunting. Find where it lives: decorators, permission classes, mixins, middleware, policy objects, row-level security, custom managers and default query scopes (`get_queryset`, ORM global filters). Write it as 5-10 lines: who is the principal, what scopes a query, which layer enforces it, which routes are public by design.
3. Enumerate entry points: HTTP routes, GraphQL resolvers, RPC methods, background jobs, webhooks, admin and internal endpoints, file download URLs, export and report endpoints, websocket handlers.
4. For each entry point trace identifier to data: where does the object ID come from (path, query, body, header, token), is the object fetched through the scoped path or a raw `get(id)`/`findById`, and is ownership or membership checked before read, write or delete.
5. Check the classic bypass shapes in [references/bypass-checklist.md](references/bypass-checklist.md): unscoped lookup, mass assignment of owner or role fields, nested or related objects (parent checked, child not), list and search endpoints that leak other tenants, bulk and batch endpoints, write paths weaker than read paths, soft-deleted or archived rows, signed URLs without scope, role checks on the UI route but not the API.
6. Verify each candidate: name the endpoint, the identity needed (anonymous, user of tenant A, low role), and the exact missing scope. Read the code path again for a guard you missed (middleware, DB policy, serializer filter). Drop the candidate if a guard holds.
7. Report confirmed findings only; keep unproven leads in a separate "needs runtime check" list.

## Report format

For each finding: title; severity (impact x reachability); endpoint or function with file and line; required identity; what is missing (the object scope, the ownership check); minimal reproduction as a request description, run only against a local or test environment; fix suggestion with the scoped query or policy to use; test to add (two tenants, A requests B's ID, expect 403 or 404).

## Verification

- Every finding names a reachable entry point, an identity and a missing check, not a pattern match.
- The authorization model summary from step 2 is in the report, so the reader can judge the guard assumptions.
- Each fix has a regression test with two principals that fails before and passes after.
- Entry points reviewed and skipped are listed with the reason (public by design, internal only).

## Pitfalls

- Reporting a missing check where a global manager, middleware or database policy already scopes the query.
- Treating the UI hiding a button as authorization.
- Returning 403 for foreign objects and 404 for missing ones leaks existence; note it as low severity, not a bypass.
- Checking only the main model: related, nested and export paths are where bypasses hide.
- Running requests against production or real customer data. Use a local or staging copy with seeded tenants.
- Listing pattern-only issues, test-only code or server-controlled constants as findings.
