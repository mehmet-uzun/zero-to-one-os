# HTTP, REST and GraphQL layer

Use after transport is shown healthy (a response arrives), or when the failure is clearly at the API exchange: auth, request format, response parsing or semantics. Commands are plain Bash; Python examples use `requests` (any HTTP client works the same way). Credentials always come from environment variables such as `API_TOKEN`; never paste a token into a command line that ends up in shell history or a report.

## Quick requests

```bash
# Full exchange: request line, headers, TLS, response headers
curl -v 'https://api.example.com/users/1' -H "Authorization: Bearer $API_TOKEN"

# Headers only
curl -sSI 'https://api.example.com/health'

# Status code only
curl -sS -o /dev/null -w '%{http_code}\n' 'https://api.example.com/health'

# Pretty JSON body
curl -sS 'https://api.example.com/users' -H "Authorization: Bearer $API_TOKEN" | python3 -m json.tool

# GraphQL: servers often answer 200 even when the query failed, so print errors explicitly
curl -sS -X POST 'https://api.example.com/graphql' \
  -H 'Content-Type: application/json' -H "Authorization: Bearer $API_TOKEN" \
  -d '{"query":"{ user(id: 1) { name email } }"}' | jq '{errors, data}'
```

`curl -v` prints the `Authorization` header it sends. Redact it before pasting any output into a report.

## Connect timeout vs read timeout in code

```python
import requests
from requests.exceptions import ConnectTimeout, ReadTimeout

try:
    resp = requests.get(url, timeout=(3.05, 30))  # (connect, read); requests has no default and can hang forever
except ConnectTimeout:
    print("cannot reach host: DNS, firewall, VPN, proxy, wrong port")
except ReadTimeout:
    print("connected, but the server did not answer in time")
```

High `time_connect` in `curl -w` is network or firewall; high `time_starttransfer` with low `time_connect` is a slow server or upstream.

## TLS

```bash
curl -vI 'https://api.example.com' 2>&1 | grep -E 'SSL|subject|expire|issuer'
openssl s_client -connect api.example.com:443 -servername api.example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

Failures: expired certificate, self-signed or missing intermediate, hostname mismatch, missing CA bundle in the runtime (containers, minimal images), an intercepting proxy re-signing traffic. `curl -k` or `verify=False` is acceptable for one diagnostic request only, never in code or config.

## Authentication

Status-only check, token from the environment:

```bash
curl -sS -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $API_TOKEN" 'https://api.example.com/me'
```

Read JWT timing claims without printing the token or the full payload:

```python
import base64, json, os, time

payload = os.environ["API_TOKEN"].split(".")[1]
payload += "=" * (-len(payload) % 4)                      # base64url padding
claims = json.loads(base64.urlsafe_b64decode(payload))
now = int(time.time())
for key in ("iss", "aud", "scope", "nbf", "iat", "exp"):
    if key in claims:
        print(key, claims[key])
if "exp" in claims:
    print("expires_in_seconds", claims["exp"] - now)
```

Checklist: token expired (`exp`) or not yet valid (`nbf`, clock skew); right scheme (`Bearer`, `Basic`, `Token`, `X-Api-Key`); right environment (staging key against production is classic); header vs query parameter; required scopes present; refresh flow actually storing the new token.

## Request format

```bash
curl -v -X POST 'https://api.example.com/endpoint' \
  -H 'Content-Type: application/json' -d '{"key":"value"}' 2>&1 | sed -E 's/(Authorization: )[^ ]+ .*/\1<REDACTED>/'
```

Content-Type and body mismatch is the silent 400 or 415:

```python
# WRONG: data= sends the string as-is; the header claims JSON but the client may form-encode dicts
requests.post(url, data='{"k":"v"}', headers={"Content-Type": "application/json"})
# RIGHT: json= serializes and sets the header
requests.post(url, json={"k": "v"})

# WRONG: Accept asks for XML, code calls .json()
requests.get(url, headers={"Accept": "text/xml"})

# RIGHT: let the client build multipart with its boundary
with open("doc.pdf", "rb") as fh:
    requests.post(url, files={"file": fh})
```

Also common: form-encoded vs JSON, missing required fields, wrong HTTP method, unencoded query parameters, trailing slash redirects that turn POST into GET.

## Response parsing

Check the Content-Type before parsing; proxies, CDNs and gateways return HTML error pages.

```python
resp = requests.post(url, json=payload, timeout=(3.05, 30))
print("status", resp.status_code)
ctype = resp.headers.get("Content-Type", "")
if "application/json" in ctype:
    print(resp.json())
else:
    print("unexpected content-type", repr(ctype), "body", repr(resp.text[:500]))
```

Failures: HTML where JSON was expected, empty body on 204 or 304, wrong charset, compressed body without the matching header.

## Semantics

The data parsed, but is it correct? Does `"status": "active"` mean what the code thinks? Does the returned ID match the requested one? Are timestamps in the expected zone? Is this page 1 of many?

## Status code detail

- **401:** header present (`curl -v`)? token valid and unexpired? scheme right? some APIs want the key as a query parameter or a custom header.
- **403:** scopes or roles, resource owned by another account, IP allowlist, CORS in a browser (check `Access-Control-Allow-Origin` and the preflight).
- **404:** path typo, trailing slash, version prefix (`/v1/` vs `/v2/`), base URL, resource ID, enumeration protection returning 404 for forbidden resources.
- **409:** duplicate create, stale `ETag` / `If-Match`, concurrent modification.
- **422:** the body usually names the bad fields; check types, required vs optional, enum values, date formats.
- **429:** read `Retry-After` (seconds or an HTTP date) and `X-RateLimit-*`; back off exponentially with jitter and a cap.
- **5xx:** 500 server bug (file with request ID); 502 upstream down; 503 overload or maintenance; 504 upstream timeout. Back off with jitter; alert on persistence.

Backoff that honors `Retry-After` in both forms:

```python
import email.utils, random, time
import requests

def with_backoff(method, url, attempts=5, cap=60, **kwargs):
    resp = None
    for attempt in range(attempts):
        resp = requests.request(method, url, **kwargs)
        if resp.status_code not in (429, 502, 503, 504):
            return resp
        header = resp.headers.get("Retry-After")
        if header and header.isdigit():
            wait = int(header)
        elif header:
            when = email.utils.parsedate_to_datetime(header)
            wait = max(0, when.timestamp() - time.time())
        else:
            wait = 2 ** attempt
        time.sleep(min(cap, wait) + random.uniform(0, 1))
    return resp
```

Only retry idempotent requests this way, or send an idempotency key (below).

## Pagination and idempotency

Pagination: confirm all results arrived. Look for `next_cursor`, `next_page`, `Link` headers, `total_count`. Offset paging (`?limit=100&offset=200`) can skip or repeat items when data shifts; cursor paging is safer for live or large data sets.

Idempotency: for non-idempotent operations (POST that creates, charges or sends), send `Idempotency-Key: <uuid>` if the API supports it so a retry does not create a duplicate. Required for payments and orders.

## Contract check

```python
def check_user(data):
    errors = []
    for field, kind in {"id": int, "email": str, "created_at": str}.items():
        if field not in data:
            errors.append(f"missing field: {field}")
        elif not isinstance(data[field], kind):
            errors.append(f"{field}: want {kind.__name__}, got {type(data[field]).__name__}")
    return errors
```

Run after API upgrades, when onboarding a new provider, or as a CI smoke check.

## Correlation IDs and provider bug report

Capture the provider's request ID for every failure; it is the fastest path through vendor support.

```python
request_id = (resp.headers.get("X-Request-Id") or resp.headers.get("X-Trace-Id")
              or resp.headers.get("CF-Ray"))
if resp.status_code >= 400:
    print(f"status={resp.status_code} request_id={request_id} date={resp.headers.get('Date')}")
```

Report template:

```text
Endpoint:    POST /api/v1/orders
Request ID:  req_abc123
Timestamp:   2026-01-15T14:30:00Z
Status:      500
Expected:    201 with an order object
Actual:      500 {"error":"internal server error"}
Repro:       curl -X POST 'https://api.example.com/api/v1/orders' -H 'Authorization: Bearer <REDACTED>' -d '{...}'
```

## Smoke test template

```python
import os
import requests

BASE_URL = os.environ.get("API_BASE_URL", "https://api.example.com")
HEADERS = {"Authorization": f"Bearer {os.environ.get('API_TOKEN', '')}"}


def test_health():
    assert requests.get(f"{BASE_URL}/health", timeout=5).status_code == 200


def test_get_user_required_fields():
    resp = requests.get(f"{BASE_URL}/users/1", headers=HEADERS, timeout=10)
    assert resp.status_code in (200, 404)
    if resp.status_code == 200:
        body = resp.json()
        assert "id" in body and "email" in body


def test_invalid_auth_returns_401():
    resp = requests.get(f"{BASE_URL}/users", headers={"Authorization": "Bearer invalid"}, timeout=10)
    assert resp.status_code == 401
```

Run with `python3 -m pytest tests/test_api_smoke.py -v`. Point it at a test environment, not production writes.

## Token hygiene and leak checklist

Redact before logging:

```python
SENSITIVE = {"authorization", "proxy-authorization", "x-api-key", "cookie", "set-cookie"}

def redact(headers):
    return {k: ("<REDACTED>" if k.lower() in SENSITIVE else v) for k, v in headers.items()}
```

- Credentials in URLs: query-string keys land in server logs, browser history and referrers; use headers.
- PII in error bodies: a 404 for `/users/123` should not reveal whether the user exists.
- Stack traces in production 500s leak paths and framework versions.
- Internal host names and private IPs in error bodies.
- Tokens echoed back in error details.
- Verbose `Server` / `X-Powered-By` headers: note for security review.
- A token that appeared in logs, errors or git history must be rotated, not just deleted.

## Finding format

```text
## Finding
Endpoint: POST /api/v1/users
Status:   422 Unprocessable Entity
Req ID:   req_abc123

## Repro
curl -X POST 'https://api.example.com/api/v1/users' \
  -H 'Content-Type: application/json' -H 'Authorization: Bearer <REDACTED>' \
  -d '{"name":"test"}'

## Root cause
Missing required field `email`; server validation rejects the request.

## Fix
-d '{"name":"test","email":"test@example.com"}'
```

Once the failing layer is isolated in your own code, continue with `debug-root-cause` and write the regression test before the fix.
