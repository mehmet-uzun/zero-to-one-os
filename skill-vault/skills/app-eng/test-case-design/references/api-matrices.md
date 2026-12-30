# API case matrices

Apply per endpoint. Seed minimal data, use factories, clean up after each test, assert the response shape (not just the status), and assert specific error messages or fields.

## Auth matrix (every authenticated endpoint)

| Case | Expected |
|---|---|
| No Authorization header | 401 |
| Malformed token | 401 |
| Expired token | 401 |
| Valid token, wrong role | 403 |
| Valid token, correct role | 2xx |
| Token of a deleted user | 401 |

Test "missing header" separately from "invalid token"; expired tokens behave differently from invalid ones.

## Input validation matrix (every POST, PUT, PATCH with a body)

| Case | Expected |
|---|---|
| Empty body `{}` | 400 or 422 |
| Each required field missing, one at a time | 400 or 422 |
| Wrong type (string where integer expected) | 400 or 422 |
| Value at min - 1 / min / max / max + 1 | 400 or 422 / 2xx / 2xx / 400 or 422 |
| Null for a required field | 400 or 422 |
| SQL injection string in a text field | rejected, or accepted and sanitized |
| XSS payload in a text field | rejected, or accepted and sanitized |
| Wrong Content-Type (xml where json expected) | 415 or 400 |

## Error codes

Cover 400, 401, 403, 404, 409 (conflict), 422 and 500 where the route can produce them. Verify that error bodies leak no stack traces or secrets.

## Pagination

First page, last page, empty result, oversized page size, page beyond the last, boundary at the page size.

## Uploads and rate limits (when present)

Uploads: valid, oversized, wrong MIME type, empty file. Rate limits: burst, per-user vs global; run these last and isolated, they interfere with parallel suites.

## Route discovery

```bash
# Next.js App Router
find ./app/api -name "route.ts" -o -name "route.js" | sort
# Express
grep -rn "router\.\(get\|post\|put\|delete\|patch\)\|app\.\(get\|post\|put\|delete\|patch\)" src/
# FastAPI
grep -rn "@\(app\|router\)\.\(get\|post\|put\|delete\|patch\)" . --include="*.py"
# Django REST framework
grep -rn "router\.register\|path(" . --include="*.py"
```

For each route read the handler first: request schema, auth requirement (middleware or decorator), return types and status codes, business rules (ownership, role checks). One describe block per endpoint keeps failures isolated.
