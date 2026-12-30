# Bypass checklist

Tick each against every entry point that handles tenant-owned data.

1. Unscoped lookup: object fetched by ID alone, ownership never compared with the principal.
2. Scope from the client: tenant or user ID taken from body, query or header instead of the session or token.
3. Mass assignment: request can set `owner_id`, `tenant_id`, `role`, `is_admin`, `status`.
4. Parent checked, child not: `/orgs/{org}/items/{item}` validates org membership but fetches item globally.
5. List, search, export, report and autocomplete endpoints return rows from other tenants.
6. Bulk and batch: array of IDs validated for the first element only, or not at all.
7. Write weaker than read: update, delete, restore, transfer, share and invite endpoints missing the check that read has.
8. State and lifecycle: soft-deleted, archived, draft or expired rows still reachable; invitation or share tokens never revoked.
9. Indirect access: signed or presigned URLs, download links, webhook callbacks, cache keys not including tenant.
10. Role escalation: user can grant themselves a role, invite as higher role, or change the membership of others.
11. Background and async: jobs, queues and scheduled tasks act on an ID without re-checking the original principal.
12. Alternate transports: the same action exposed over REST, GraphQL, websocket and an internal route with different guards.
13. Rate and enumeration: sequential IDs make a missing check cheap to exploit (raises severity, not a bypass by itself).
