# Review checklist, pre-release gate and false positives

Use this for the passive review of code you touch and for the pre-release check. A FAIL needs a fix or an explicit, documented exception from the owner.

## Domain checklist (PASS or FAIL)

### Secrets
- [ ] No hard-coded API keys, tokens or passwords in source, tests that hit real services, or config.
- [ ] Secrets come from the environment or a secret store and fail closed when missing.
- [ ] Local env files are git-ignored; only `.env.example`-style templates are committed.
- [ ] No secrets in git history (if there are: `secrets-management` for rotation and clean-up).

### Input validation
- [ ] Every external input is validated on the server with a schema (type, length, range, format), allowlist rather than denylist.
- [ ] File uploads restricted by size, type (content check, not only extension) and stored outside web roots with server-generated names.
- [ ] Error messages for invalid input do not reveal internals.

### Queries and commands
- [ ] Every database query is parameterized or built by a query builder; no string concatenation.
- [ ] No shell strings with untrusted parts; process APIs take argument lists.

### Authentication and authorization
- [ ] Session tokens live in HttpOnly cookies (Secure in production over TLS, SameSite set), not in localStorage.
- [ ] Every sensitive operation checks authorization on the server, including object ownership and tenant scope.
- [ ] Row-level security or equivalent scoping where the database supports it and the data is multi-tenant.
- [ ] Passwords hashed with an adaptive algorithm; comparisons of secrets are constant-time.

### XSS and CSRF
- [ ] User-provided HTML is sanitized with a maintained sanitizer; framework auto-escaping is not bypassed.
- [ ] A Content Security Policy restricts `script-src` (no `unsafe-inline` or `unsafe-eval` without a removal plan).
- [ ] Cookie-authenticated state-changing requests have CSRF protection (token, or at minimum a custom header plus SameSite=Lax).

### Abuse and availability
- [ ] Rate limits on authentication, expensive and abuse-prone endpoints, per user and per IP.
- [ ] Request body, page size and upload limits; timeouts on outbound calls.

### Sensitive data exposure
- [ ] No passwords, tokens, card numbers or full personal records in logs.
- [ ] Users see generic errors; stack traces and internal messages stay in server logs.

### Dependencies
- [ ] Lockfile committed; CI installs reproducibly (`npm ci`, `pip install --require-hashes`, and so on).
- [ ] No known high or critical advisories open in direct dependencies (deeper work: `supply-chain-audit`).

## Security tests worth adding

```typescript
test('requires authentication', async () => {
  expect((await fetch('/api/protected')).status).toBe(401)
})
test('rejects another user\'s object', async () => {
  const res = await fetch('/api/orders/' + otherUsersOrderId, { headers: { Authorization: 'Bearer ' + userToken } })
  expect([403, 404]).toContain(res.status)
})
test('rejects invalid input', async () => {
  const res = await fetch('/api/users', { method: 'POST', body: JSON.stringify({ email: 'not-an-email' }) })
  expect(res.status).toBe(400)
})
test('rate limits login', async () => {
  const codes = await Promise.all(Array.from({ length: 30 }, () => login('acme-user', 'wrong').then(r => r.status)))
  expect(codes).toContain(429)
})
```

## Pre-release gate

Before a production release, every line is PASS or has a documented exception: secrets, input validation, parameterized queries, output sanitization, CSRF, token handling, authorization checks, rate limiting, HTTPS in production, security headers, generic errors, log hygiene, dependency advisories, CORS allowlist, upload validation.

## High-signal patterns

| Pattern | Typical severity | Fix |
|---|---|---|
| Hard-coded secret | Critical | environment or secret store, rotate the exposed one |
| Shell command with user input | Critical | argument-list API, allowlist, no shell |
| String-concatenated SQL | Critical | parameterized query |
| Plaintext password comparison or storage | Critical | adaptive hash and its verify function |
| Route without an authentication or authorization check | Critical | middleware or explicit check |
| Balance or quota check without a lock or transaction | Critical | `SELECT ... FOR UPDATE` or an atomic update |
| `innerHTML = userInput` | High | `textContent` or a sanitizer |
| `fetch(userProvidedUrl)` on the server | High | destination allowlist (below) |
| No rate limit on login or expensive endpoints | High | rate limiter keyed by user and IP |
| Logging passwords or tokens | Medium | redact before logging |

Severity here is a starting point; reachability and impact decide the final rating.

## Known false positives

Check context before flagging:

- Values in `.env.example`, `.env.sample` or `.env.template` files (placeholders, not secrets).
- Credentials clearly marked as test-only for a local fake service, in test files.
- Keys meant to be public (publishable client keys, public analytics IDs).
- SHA-256 or MD5 used for checksums or cache keys, not for passwords.
- Missing TLS, `Secure` cookies or HSTS in local development: TLS usually comes from a proxy in production. Make `Secure` conditional on a production flag rather than breaking local HTTP, and do not recommend HSTS casually (it can lock users out for the max-age).
- Redirects or URL navigation where the target is not fully attacker-controlled: informational at most; some features legitimately redirect anywhere, but must still restrict the scheme to http or https.
- CSRF on APIs authenticated only by an `Authorization` header (no cookies): not applicable.
- `app.run(debug=True)` or dev servers in local-only scripts: flag only when it is the production entrypoint.

## Outbound requests

When server code fetches a URL that input influences (previews, imports, webhooks, integrations):

- Allowlist destinations (hosts or domains); if any host must be allowed, at least allow only `http` and `https`.
- Resolve the host and reject loopback, private, link-local and cloud metadata addresses; re-check after redirects, or disable redirects.
- Set connect and read timeouts and cap the response size; stream and abort past the cap.
- Do not forward the caller's cookies or authorization headers; send only the headers the integration needs.
- Keep TLS certificate verification on.
- Treat the response as untrusted input: validate before parsing deeper or storing.
- Resolve once, check every record, and connect to the checked address; a check followed by a normal fetch is open to DNS rebinding. Full layer list: [outbound-ssrf-layers.md](outbound-ssrf-layers.md).
