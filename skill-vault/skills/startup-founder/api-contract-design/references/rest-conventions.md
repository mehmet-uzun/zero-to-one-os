# REST conventions

Defaults for HTTP APIs when the repository has no convention of its own. Where the repo already decided (casing, envelope, versioning), follow the repo and stay consistent across every endpoint.

## Resources and URLs

```
# Plural, lowercase, kebab-case nouns
GET    /v1/team-members
GET    /v1/team-members/{memberId}
POST   /v1/team-members
PUT    /v1/team-members/{memberId}
PATCH  /v1/team-members/{memberId}
DELETE /v1/team-members/{memberId}

# Sub-resources for ownership, one level deep only
GET    /v1/users/{userId}/orders            # not /users/{id}/orders/{id}/items
GET    /v1/orders/{orderId}/items           # address the child directly instead

# Actions that do not map to CRUD: POST, used sparingly
POST   /v1/orders/{orderId}/cancel

# Bulk create with per-item results
POST   /v1/orders/batch
```

| Good | Bad | Why |
|---|---|---|
| `/v1/team-members` | `/v1/getMembers` | Verb in URL; the method is the verb |
| `/v1/users` | `/v1/user` | Collections are plural |
| `/v1/team-members` | `/v1/team_members` | kebab-case in paths |
| `/v1/orders?status=active` | `/v1/active-orders` | Filters are query parameters |

Field casing: one convention for the whole API (camelCase is the common JSON default; snake_case is fine when the repo already uses it). Never mix.

## Methods

| Method | Safe | Idempotent | Use for |
|---|---|---|---|
| GET | Yes | Yes | Read a resource or collection; never side effects |
| POST | No | No | Create in a collection, trigger an action |
| PUT | No | Yes | Replace a whole resource |
| PATCH | No | Not by default | Partial update |
| DELETE | No | Yes | Remove a resource |

Make retried creates safe by accepting an `Idempotency-Key` request header on POST (and PATCH where needed) and documenting it in the contract; how the server stores and replays keys belongs to `backend-resilience`.

## Status codes

```
200 OK                    GET, PUT, PATCH with a body
201 Created               POST that created a resource; include Location: /v1/users/abc-123
202 Accepted              Long-running work started; Location points to a status resource
204 No Content            DELETE, or PUT/PATCH without a body
304 Not Modified          Conditional GET matched (ETag / If-None-Match)

400 Bad Request           Malformed syntax: unparsable JSON, wrong types, missing body
401 Unauthorized          Missing or invalid credentials (authentication)
403 Forbidden             Authenticated but not allowed (authorization)
404 Not Found             Resource does not exist (or is hidden from this caller)
406 Not Acceptable        Accept header asks for a representation the API does not serve
409 Conflict              Duplicate or state conflict
410 Gone                  Endpoint or version removed after its Sunset date
412 Precondition Failed   If-Match did not match (optimistic concurrency)
422 Unprocessable Content Well-formed request that breaks validation or business rules
429 Too Many Requests     Rate limit exceeded; include Retry-After

500 Internal Server Error Unexpected failure; never expose details
502 Bad Gateway           Upstream failed
503 Service Unavailable   Overload or maintenance; include Retry-After
```

Pick one rule for 400 versus 422 and apply it everywhere: 400 when the request cannot be parsed or typed, 422 when it parses but the values are invalid.

```
# Bad: 200 for everything
HTTP/1.1 200 OK
{ "status": 200, "success": false, "error": "Not found" }

# Good: the status code carries the outcome
HTTP/1.1 404 Not Found
Content-Type: application/problem+json
```

## Response shape

- Single resource: the resource object, or `{ "data": { ... } }` if the API uses an envelope. Choose one style per API: an envelope suits public APIs that carry `meta` and `links`; flat bodies suit internal APIs.
- Collections are always paginated and carry pagination metadata.
- Dates are RFC 3339 / ISO 8601 strings in UTC; identifiers are opaque strings; money is an integer in the smallest unit plus an ISO 4217 currency, or a decimal string.
- Return only the fields the consumer needs; list items may use a summary representation and the single-resource endpoint the full one.

## Errors: RFC 9457 Problem Details

Every error response uses `Content-Type: application/problem+json`:

```json
{
  "type": "https://api.example.com/problems/validation-error",
  "title": "Request validation failed",
  "status": 422,
  "detail": "2 fields are invalid.",
  "instance": "/v1/users",
  "code": "VALIDATION_ERROR",
  "errors": [
    { "field": "email", "issue": "Must be a valid email address" },
    { "field": "age", "issue": "Must be between 0 and 150" }
  ]
}
```

```yaml
components:
  schemas:
    ProblemDetails:
      type: object
      required: [type, title, status]
      properties:
        type:     { type: string, format: uri-reference }
        title:    { type: string }
        status:   { type: integer }
        detail:   { type: string }
        instance: { type: string, format: uri-reference }
        code:
          type: string
          description: Machine-readable application error code (extension member).
        errors:
          type: array
          description: Per-field validation errors (extension member).
          items:
            type: object
            required: [field, issue]
            properties:
              field: { type: string }
              issue: { type: string }
```

- `code` is stable and documented in an error-code catalog; `title` stays the same for every occurrence of a `type`.
- Messages are actionable for the client and never contain stack traces, SQL, class names or internal hostnames.
- Add a request or trace identifier (for example in `instance` or a response header) so support can correlate logs.
- gRPC does not use this shape; see [grpc-protobuf.md](grpc-protobuf.md).

## Pagination

| Use case | Pattern |
|---|---|
| Admin screens, small data (under about 10k rows), "jump to page N" | Offset (`page`, `pageSize` or `offset`, `limit`) |
| Feeds, infinite scroll, large or fast-growing tables | Cursor |
| Public APIs | Cursor by default, offset optional |
| Search results | Offset (users expect page numbers) |

```
GET /v1/users?limit=20&cursor=eyJpZCI6MTIzfQ
```

```sql
-- fetch one extra row to know whether a next page exists
SELECT * FROM users WHERE id > :cursor_id ORDER BY id ASC LIMIT 21;
```

```json
{ "data": [ ... ], "meta": { "hasNext": true, "nextCursor": "eyJpZCI6MTQzfQ" } }
```

- Offset is slow on deep pages (`OFFSET 100000`) and skips or repeats rows under concurrent inserts; cursors are stable but cannot jump.
- Cursors are opaque to clients; encode the sort key, never expose raw SQL.
- Define a default page size (20) and enforce a maximum (100); reject or clamp larger values consistently.
- Use the same parameter names on every collection endpoint.

## Filtering, sorting, search, field selection

```
GET /v1/orders?status=active&customerId=abc-123          # equality
GET /v1/products?price[gte]=10&price[lte]=100            # bracket operators
GET /v1/orders?createdAt[after]=2025-01-01
GET /v1/products?category=electronics,clothing           # multiple values
GET /v1/orders?customer.country=US                       # nested field
GET /v1/products?sort=-featured,price,-createdAt         # multi-sort, "-" = descending
GET /v1/products?q=wireless+headphones                   # full-text search
GET /v1/users?fields=id,name,email                       # sparse fieldsets
GET /v1/orders?fields=id,total,status&include=customer   # related data in one call
```

Allowlist filterable and sortable fields in the contract; reject unknown ones with a 400 or 422 Problem.

## Rate limiting

```
HTTP/1.1 429 Too Many Requests
Content-Type: application/problem+json
Retry-After: 60
RateLimit-Policy: "default";q=100;w=60
RateLimit: "default";r=0;t=60
```

`RateLimit-Policy` states the quota (`q` requests per `w` seconds) and `RateLimit` the remaining units (`r`) and seconds until reset (`t`), per the IETF HTTPAPI rate-limit headers draft. Send `Retry-After` on every 429 and 503. Document limits per tier (anonymous by IP, authenticated by user, service-to-service by client) in the contract.

## Caching and concurrency

- Cacheable GETs return `Cache-Control` and an `ETag` (or `Last-Modified`); honor `If-None-Match` with 304.
- Updates that must not overwrite concurrent edits require `If-Match` and return 412 on mismatch.
- Support compression (`Accept-Encoding: gzip`) and set payload size limits.

## Authentication in the contract

- Declare every scheme under `components.securitySchemes`: `http` bearer (JWT or opaque), `apiKey` in a header for service-to-service, `oauth2` with Authorization Code + PKCE for user clients and Client Credentials for services; no implicit or password grants.
- Apply security globally or per operation; mark public operations with `security: []` explicitly.
- 401 for missing or invalid credentials, 403 for insufficient permission or scope.
- Never put secrets or personal data in URLs.

## Versioning and deprecation

- URL major version (`/v1/`) is the default: explicit, easy to route and cache. Header or media-type versioning (`Accept: application/vnd.acme.v2+json`) keeps URLs clean but is harder to test; use only if the repo already does.
- Do not version until needed; keep at most two active major versions (current and previous).

| Non-breaking (same version) | Breaking (new major version or deprecation cycle) |
|---|---|
| Add an endpoint | Remove or rename an endpoint, field or parameter |
| Add an optional request field or query parameter | Make an optional field or parameter required |
| Add a response field | Change a field's type, format or meaning |
| Make a required request field optional | Remove an enum value; add one to a response consumers switch on |
| Add an error `code` to a documented status | Change the URL structure, auth method or error format |

Deprecation timeline:

1. Announce with a migration guide; six months' notice for public APIs.
2. Send `Deprecation` (RFC 9745, for example `Deprecation: @1767225600`), `Sunset` (RFC 8594, `Sunset: Fri, 01 Jan 2027 00:00:00 GMT`) and a `Link` to the migration guide on every deprecated response.
3. Monitor remaining traffic per client.
4. After the sunset date return `410 Gone` with a Problem body that points to the replacement.

## Ship checklist

- [ ] Resource URLs follow the naming rules (plural, kebab-case, no verbs, nesting at most one level).
- [ ] Correct method per operation; GET has no side effects.
- [ ] Specific status codes, 201 + `Location` for creates, never 200 for errors.
- [ ] Input validated by schema at the boundary.
- [ ] Every error returns Problem Details with a documented `code`.
- [ ] Every list endpoint is paginated with a default and a maximum page size.
- [ ] Authentication required, or the operation explicitly marked public.
- [ ] Authorization checked per object (a caller reaches only its own resources).
- [ ] Rate limits configured and advertised.
- [ ] Responses leak no internals (stack traces, SQL errors, internal IDs).
- [ ] Naming and casing match the existing endpoints.
- [ ] The OpenAPI spec is updated and the review gate passes.
