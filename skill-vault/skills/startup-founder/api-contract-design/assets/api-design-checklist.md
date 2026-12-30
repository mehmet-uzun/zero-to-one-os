# API pre-merge checklist

Complements the ship checklist in `references/rest-conventions.md` (naming, methods, status codes, validation, error format, pagination, auth, rate limits, leaks, spec updated); items here do not repeat it. Copy into the PR description and tick with evidence.

## Contract

- [ ] One authoritative artifact named; consumers and provider owner recorded.
- [ ] Review gate outputs attached (lint, breaking changes, scorecard).
- [ ] Breaking changes carry a version bump or an approved migration plan.
- [ ] Generated types and clients regenerated; drift check clean.

## Collections

- [ ] Default page size defined (for example 20) and maximum enforced (for example 100).
- [ ] Filtering, sorting and search parameters allowlisted and documented.
- [ ] Sparse fieldsets or `include=` offered where payloads are large.

## Versioning

- [ ] Versioning strategy stated (URL, header or media type) and applied to every endpoint.
- [ ] Deprecation policy documented: notice period, `Deprecation` and `Sunset` headers, 410 after sunset.

## Errors

- [ ] Every documented `code` appears in the error-code catalog.
- [ ] Field-level errors returned together, not one per request.
- [ ] Each error carries a request or trace identifier for support.

## Authentication and authorization

- [ ] Token expiry and refresh behavior documented.
- [ ] Scopes or roles per operation documented.

## Rate limiting

- [ ] Limits defined per tier or endpoint.
- [ ] `RateLimit` and `RateLimit-Policy` headers sent; `Retry-After` on 429 and 503.

## Documentation

- [ ] Request and response examples for every operation, valid against their schemas.
- [ ] Error responses documented per operation.
- [ ] Authentication flow and getting-started steps documented.
- [ ] Changelog entry written.

## Testing

- [ ] Unit tests for business rules.
- [ ] Integration tests per endpoint, including each documented error.
- [ ] Provider responses validated against the contract; consumer fixtures validated too.
- [ ] Edge cases: empty collections, nulls, maximum page size, unknown enum values.
- [ ] Load or performance test for heavy endpoints.

## Security

- [ ] Injection prevented (parameterized queries, no string-built commands).
- [ ] Output encoded where user content may reach HTML (XSS).
- [ ] CORS limited to known origins.
- [ ] HTTPS enforced (`Strict-Transport-Security`).
- [ ] No sensitive data in URLs or query strings; no secrets in responses or logs.
- [ ] Mass assignment blocked: writable fields allowlisted.

## Performance

- [ ] Database queries indexed; no N+1 query patterns.
- [ ] Caching strategy defined; `Cache-Control` and `ETag` on cacheable GETs.
- [ ] Payload size limits set.

## Operations

- [ ] Structured logs with correlation IDs, no personal data.
- [ ] Error tracking and alerts configured.
- [ ] Latency, error-rate and throughput metrics per operation.
- [ ] Health check endpoint available.
