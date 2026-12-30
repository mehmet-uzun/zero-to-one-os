# HTTP API and integration tests

Test the contract at the boundary: the route, the real code path, the response shape. Case matrices (auth, validation, error codes, pagination) live in `test-case-design` (references/api-matrices.md); this file covers how to wire them.

## Discover routes first

```bash
find ./app/api -name "route.ts" | sort                                              # Next.js App Router
grep -rn "router\.\(get\|post\|put\|delete\|patch\)" src/                          # Express
grep -rn "@\(app\|router\)\.\(get\|post\|put\|delete\|patch\)" . --include="*.py"  # FastAPI
grep -rn "router\.register\|path(" . --include="*.py"                              # Django REST
```
Read each handler: request schema, auth middleware, return types, status codes, business rules (ownership, roles).

## Principles

- Exercise the real code path: call the handler or the HTTP app, not helper functions that bypass it.
- Real database via a container or in-memory engine for integration tests; do not mock the database there. Reset state between tests (truncate tables, clear queues and caches), tear down in `afterAll`, set timeouts (integration tests under about 30 seconds each).
- Real HTTP requests against the app (supertest, httpx, the framework test client): assert status, body shape, headers, and that sensitive fields never appear.
- Contract tests: define the required fields once and assert them on every code path (sandbox and production, flag on and off).
- One describe block per endpoint; seed minimal data; create data with factories; no hardcoded ids.
- Message consumers: use a real broker or container, assert the message was consumed and the side effect happened.
- Many vendors or wire dialects behind one interface: a single table-driven contract test, one row per vendor, real client against a network-level fake. Each contract has exactly one owning test.
- Rate-limit tests last and isolated.

## Examples

```typescript
// Node: supertest against the app, real test database
beforeEach(async () => { await pool.query("TRUNCATE TABLE users CASCADE"); });
it("creates a user without leaking the password", async () => {
  const res = await request(app).post("/api/users").send({ name: "Ada", email: "ada@example.com", password: "s3cret-pass" }).expect(201);
  expect(res.body).toMatchObject({ name: "Ada", email: "ada@example.com" });
  expect(res.body).not.toHaveProperty("password");
});
```

```typescript
// Next.js route handler without a server
const res = await GET(new NextRequest("http://localhost/api/markets?limit=invalid"));
expect(res.status).toBe(400);
```

Dependency-injected collaborators: replace external systems (payment, email, object storage) with fakes at the boundary; keep your own services real.
