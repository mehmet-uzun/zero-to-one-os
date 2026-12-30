# Static scan checks

What `scripts/readiness_scan.py` checks, how severe each item is, and the usual fix. The scan reads files only; every FAIL is a lead to confirm by opening the reported line, not a finding by itself.

Statuses: `PASS`, `FAIL` (pattern found or required thing missing), `SKIP` (stack not present), `MANUAL` (needs the user's confirmation), `ERROR` (the check crashed; result unknown, never a pass). Test, spec, fixture and mock paths are excluded from all automated checks.

Verdict and exit code: any open critical item gives `DO_NOT_SHIP` (1); otherwise any crashed check gives `SCAN_INCOMPLETE` (3); otherwise any open high item gives `SHIP_WITH_CAUTION` (2); otherwise `CLEAR_TO_SHIP` (0). Advisory items never change the verdict.

## Automated checks

| Id | Check | Severity | Stack | Usual fix |
|---|---|---|---|---|
| SEC-01 | No API keys or secrets in client-side code | critical | all | Move to server-side env vars; proxy calls that need the secret through an API route; rotate the exposed key |
| SEC-04 | CORS not wildcard | critical | all | Allow the specific origins only |
| SEC-05 | CSRF protection on state-changing routes | critical | js | Framework-native CSRF middleware or same-site cookie plus token |
| SEC-06 | Server-side input validation | high | all | A schema validator on every endpoint that accepts input |
| SEC-07 | Rate limiting on auth and sensitive endpoints | high | all | Start with login, register, password reset, anything that sends mail or costs money |
| SEC-08 | Passwords hashed with a slow hash | critical | all | bcrypt, argon2, scrypt or pbkdf2; never md5/sha1/sha256 for passwords |
| SEC-11 | Content-Security-Policy configured | high | HTML-serving apps | Set a CSP header; skipped for JSON-only APIs |
| SEC-13 | No eval or unsanitized raw HTML injection | high | js | Remove eval; sanitize before injecting HTML |
| SEC-14 | No sensitive data in URLs or logs | high | all | Secrets in body or headers, redact fields before logging, never log whole request objects |
| SEC-17 | No `.env` file at risk of commit | critical | all | Add `.env*` to `.gitignore`; if it was ever committed, rotate every value and purge history |
| SEC-18 | `.env` listed in `.gitignore` | critical | all | Add the entry |
| DB-03 | Parameterized queries (no string-built SQL) | critical | all | Placeholders or the ORM's query builder |
| DB-05 | Connection pooling configured | high | all | Pool size from expected concurrency; use the provider's pooler endpoint where one exists |
| DB-06 | Migrations under version control | high | all | Use the framework's migration system; no manual production schema edits |
| DB-07 | Row-level security on every table | critical | Supabase | Enable RLS and write policies per table |
| DB-08 | No service-role key in client code | critical | Supabase | Service-role key only in server code |
| DB-12 | PII columns encrypted at rest | high | all | Column or application-level encryption for SSN, card, passport fields |
| DEPLOY-09 | Health check endpoint exists | high | all | `/healthz` or `/readyz` that also checks critical dependencies |
| DEPLOY-10 | Structured logging in server code | high | all | A structured logger with timestamps and request ids instead of raw console output |
| CODE-01 | No console logging in client production code | high | js | Remove or strip at build time |
| CODE-03 | No empty catch blocks | high | all | Log with context and handle or rethrow |
| CODE-07 | No deferred security TODOs | critical | all | Implement the deferred check or disable the endpoint |
| CODE-09 | Error boundaries in place | high | react | An error boundary at each layout boundary |
| CODE-10 | No stack traces in error responses | high | all | Generic message to the client, full trace in server logs |
| CODE-11 | No disabled security lint rules | high | js | Fix the code; if unavoidable, explain the suppression in a comment |
| CODE-12 | Lockfile present | high | all | Commit the lockfile |
| CODE-13 | No `*` or `latest` versions | high | js | Pin a version range |
| CODE-14 | TypeScript strict mode | advisory | ts | `"strict": true`, migrate incrementally |
| CODE-15 | No mock, fake, stub or not-implemented leftovers | high | all | Replace with the real implementation or remove the dead path; abstract-method `NotImplementedError` is fine, say so |
| AI-01 | System prompt not in client-accessible code | critical | ai | Keep prompts server-side |
| AI-02 | No user input concatenated into prompts | critical | ai | Separate roles, delimit untrusted content, validate tool calls |
| AI-03 | No model API keys in client code | critical | ai | Proxy model calls through the server |
| AI-05 | Model output sanitized before rendering | high | ai | Escape or sanitize before injecting as HTML |
| DEP-01 | No git or URL dependencies | high | js | Published packages with version ranges |
| DEP-05 | No suspicious install scripts | high | js | Review and remove; use `--ignore-scripts` in CI |
| DEP-06 | No wildcard dependency versions | high | js | Pin |
| FE-01 | Title, description and social meta tags | advisory | web | Add to the root layout |
| FE-02 | Favicon | advisory | web | Add |
| FE-03 | Custom 404 page | advisory | web | Add a not-found page that helps users back |
| FE-09 | `robots.txt` present | advisory | web | Add |
| OBS-01 | Error monitoring configured | advisory | all | Any error-tracking or tracing SDK |
| OBS-03 | Structured logging library | advisory | all | Structured logger with request ids |

## Manual checks

The scanner never answers these. Ask the user; pass confirmed ids with `--confirm`. Unconfirmed items stay open (`MANUAL`) and count toward the verdict unless `--auto-only` is used.

| Id | Check | Severity |
|---|---|---|
| SEC-02 | Every route checks authentication, classified public or protected | critical |
| SEC-03 | HTTPS enforced, HTTP redirected | critical |
| SEC-10 | Sessions invalidated server-side on logout | high |
| DB-01 | Backups configured | critical |
| DB-02 | Backup restore actually tested | critical |
| DB-04 | Separate development and production databases | high |
| DB-11 | Application uses a non-root database user | high |
| DEPLOY-01 | All required env vars set in production | critical |
| DEPLOY-02 | TLS certificate installed and valid | critical |
| DEPLOY-05 | Rollback plan exists | high |
| DEPLOY-06 | Staging test passed before production | high |
| AI-07 | Agent permissions scoped, no unrestricted tool access | high |
| AI-08 | No sensitive data sent to third-party models without consent | high |
| FE-04 | Responsive layout tested on mobile | high |
| OBS-05 | Uptime monitoring configured | high |

## Known false positives

- SEC-04 `cors()` with no options is flagged even when a proxy restricts origins: check the deployed headers.
- SEC-06 passes as soon as any validation library is imported anywhere; it does not prove every endpoint validates.
- SEC-14 matches `key=` in unrelated code (`sort(key=...)`).
- DB-03 matches template strings that merely contain SQL keywords; confirm user input reaches the string.
- DEPLOY-09 matches any `/status` string.
- CODE-15 matches legitimate abstract methods that raise `NotImplementedError`.

When a FAIL is a false positive, say so in the report with the line you checked. Never edit the scanner thresholds to make a result disappear.
