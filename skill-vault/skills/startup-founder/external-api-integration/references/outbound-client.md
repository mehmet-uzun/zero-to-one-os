# Outbound client for a third-party API

Use the repository's existing HTTP client, resilience library and error types. The shapes below are defaults for a repo that has none.

## Contents

- Layout
- Configuration
- Retry decision table
- Backoff and rate-limit headers
- Idempotency keys
- Pagination
- Error mapping
- Logging and tracing
- Provider-agnostic send interface
- URLs returned by the provider
- Results as values and cancellation
- Tests

## Layout

Match an existing connector first. Common shapes:

```text
integrations/acme/            providers/acme/            src/integrations/acme/
  config.py                     __init__.py                index.ts
  client.py      (transport)    provider.py                client.ts
  models.py      (mapping)      config.py                  types.ts
  connector.py   (entrypoint)                              acme.test.ts
```

Layer responsibilities:

| Layer | Does | Does not |
|---|---|---|
| Config | Reads and validates settings, fails fast at startup | Call the network |
| Transport (service) | Raw HTTP: auth header, API version header, timeouts, trace headers | Map domain types, retry |
| Manager | Maps requests and responses to your types, maps provider errors to typed errors, paginates | Know about HTTP status codes in callers |
| Resilience | Retries, throttling, circuit breaker or bulkhead if the repo uses them | Retry non-retryable errors |
| Connector entrypoint | The one interface the rest of the app calls; registered like the other connectors | Hold business logic |

Write every method the feature needs in full; no placeholder methods.

## Configuration

```python
# integrations/acme/config.py
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class AcmeConfig:
    base_url: str
    api_key: str
    api_version: str
    connect_timeout_s: float = 5.0
    read_timeout_s: float = 30.0

    @staticmethod
    def from_env() -> "AcmeConfig":
        missing = [k for k in ("ACME_BASE_URL", "ACME_API_KEY", "ACME_API_VERSION") if not os.environ.get(k)]
        if missing:
            raise RuntimeError(f"missing configuration: {', '.join(missing)}")  # names only, never values
        base_url = os.environ["ACME_BASE_URL"].rstrip("/")
        if not base_url.startswith("https://"):
            raise RuntimeError("ACME_BASE_URL must use https")
        return AcmeConfig(base_url, os.environ["ACME_API_KEY"], os.environ["ACME_API_VERSION"])
```

- Pin the provider API version explicitly in configuration or the client constructor; never rely on the account's default version.
- One credential per environment and per service; separate variables for sandbox and production.
- Prefer the SDK's client instance pattern over module-level global keys where the SDK offers both.

## Retry decision table

| Outcome | Retry? | Notes |
|---|---|---|
| Connection refused, DNS failure, connect timeout | Yes | Request did not reach the provider |
| Read timeout after sending | Only for idempotent methods or with an idempotency key | The provider may have applied the write |
| 408, 429 | Yes | Honor `Retry-After` |
| 500, 502, 503, 504 | Yes | Honor `Retry-After` on 503 |
| 401 | Once, after refreshing an OAuth token; otherwise no | Never retry a static bad key |
| 400, 403, 404, 409, 422 | No | Map to a typed error |
| Provider-specific "conflict: another consumer active" | No | Fix configuration (see webhook vs polling) |

Limits: 3 to 5 attempts, an overall deadline per logical operation, and a retry budget so retries cannot multiply load during an outage.

## Backoff and rate-limit headers

Wait time, in order of preference:

1. `Retry-After` header: seconds (`Retry-After: 2`) or an HTTP date.
2. Provider's documented wait field in the body (for example a `retry_after` number in the error payload).
3. `RateLimit` header from the IETF rate-limit fields draft (`RateLimit: "default";r=0;t=30`, where `t` is seconds until quota resets), or the provider's `X-RateLimit-Reset`.
4. Exponential backoff with full jitter: `sleep = random(0, min(cap, base * 2**attempt))`, base 0.5 to 1 s, cap 30 s.

```python
import email.utils, random, time

def retry_after_seconds(headers: dict, body: dict | None, attempt: int, base=0.5, cap=30.0) -> float:
    """headers: response headers with lower-cased names."""
    value = headers.get("retry-after")
    if value:
        if value.isdigit():
            return float(value)
        parsed = email.utils.parsedate_to_datetime(value)
        return max(0.0, parsed.timestamp() - time.time())
    if body and isinstance(body.get("retry_after"), (int, float)):
        return float(body["retry_after"])
    ratelimit = headers.get("ratelimit", "")
    for part in ratelimit.split(";"):
        if part.strip().startswith("t="):
            return float(part.strip()[2:])
    return random.uniform(0, min(cap, base * 2 ** attempt))
```

Throttle on the client side below the documented limit (token bucket per credential) when the job is a bulk sync; reacting only to 429 wastes quota and can trigger provider penalties.

## Idempotency keys

- Send an `Idempotency-Key` header (or the provider's equivalent field) on every POST and PATCH that may be retried.
- Generate the key once per logical operation, when the local record is created, and store it with that record. Retries, process restarts and re-queued jobs reuse the stored key.
- Usage or event ingestion APIs usually take a per-event transaction or event ID: fix it when the event is recorded, from a UUID stored with the event or a value derived from the source record.
- Keys have provider-defined lifetimes; do not reuse a key for a different payload.

## Pagination

- Follow the provider's cursor, page token or `Link: rel="next"` until it is absent.
- Guard against loops: stop if the same cursor repeats, and set a maximum page count per run.
- For long syncs, persist the last cursor so a restart resumes instead of re-reading everything.
- Use the largest page size the provider allows when it reduces calls without breaching payload limits.

## Error mapping

```typescript
// src/integrations/acme/errors.ts
export class AcmeError extends Error {
  constructor(message: string, readonly status: number, readonly providerRequestId?: string) { super(message); }
}
export class AcmeAuthError extends AcmeError {}
export class AcmeRateLimitError extends AcmeError {
  constructor(message: string, status: number, readonly retryAfterSeconds: number, id?: string) { super(message, status, id); }
}
export class AcmeValidationError extends AcmeError {}
export class AcmeUnavailableError extends AcmeError {}
```

- Callers handle typed errors, not raw status codes or provider payloads.
- Never forward a provider's raw error body to your own API clients; translate to your error envelope (the repo's, or RFC 9457 Problem Details).
- Keep the provider's request ID on the error and in logs; support tickets need it.

## Logging and tracing

Log per call: provider, operation, path template (not the full URL if it carries tokens), status, duration, attempt number, provider request ID, idempotency key. Never log: `Authorization` or API key headers, signing secrets, full request or response bodies that carry personal data.

Propagate trace context (`traceparent`) and create a span per provider call so retries, timeouts and breaker trips are visible.

## Provider-agnostic send interface

When the capability is interchangeable (email, SMS, push, storage), put one interface in front of provider adapters so switching providers and routing non-production traffic are configuration changes:

```typescript
export interface OutboundEmail { to: string; subject: string; html: string; text: string; tags?: Record<string, string>; }
export interface EmailSender { send(message: OutboundEmail): Promise<{ id: string }>; }

export function emailSenderFromEnv(env = process.env): EmailSender {
  switch (env.EMAIL_PROVIDER) {
    case "capture": return new CaptureInboxSender(env.EMAIL_CAPTURE_URL!, env.EMAIL_CAPTURE_TOKEN!);
    case "acme":    return new AcmeEmailSender(env.ACME_EMAIL_TOKEN!);
    default: throw new Error("EMAIL_PROVIDER must be set");
  }
}
```

- Non-production config selects the capture or sandbox adapter; make production the explicit choice, never the fallback.
- Email: always populate a plain-text part, send from a verified domain with SPF, DKIM and DMARC in place, and keep transactional and marketing mail on separate sending domains or streams.
- Treat every send as a fallible network call: check the response, log failures with recipient reference, template and status, and surface an actionable error.

## URLs returned by the provider

API responses often contain URLs (output files, download links, callbacks). Fetching them with the credentialed client is a leak path: some SDKs wrap every `https:` string in a response as a downloadable object that is fetched by a client with the `Authorization` header set at client level, so a URL controlled by a model, a user or a third party receives your token.

- Fetch response-supplied URLs with a separate, credential-free HTTP client. Attach the provider's auth header only when the host exactly matches an allowlist of the provider's own API and storage hosts.
- Accept `https:` only (and `data:` URIs only when you decode them locally, with a size cap); reject `http:`, `file:` and other schemes, and do not follow redirects to a different host with credentials.
- Resolve and block private, loopback and link-local addresses (SSRF) before fetching, and cap download size and time.
- Never let model-generated or user-supplied text choose a local file path or URL that the SDK will upload or fetch with your credential; map such inputs through your own allowlist first.
- When reviewing a third-party SDK, read how it fetches output URLs and which headers the shared client carries; if the client has default auth headers, treat response URLs as untrusted.

## Results as values and cancellation

- Where the SDK returns a `{ data, error }` pair instead of throwing, keep that shape at your connector boundary too, and map `error` to your typed errors in one place. Do not mix thrown and returned failures in one layer.
- A cancelled request (abort signal, timeout, shutdown) is not a provider error: report it separately, with no status code, and decide by checking `signal.aborted` (or the language's cancellation flag), never by matching the error message text. Cancelled calls must not be retried by the resilience layer and must not trip a circuit breaker.
- Expose a per-call options argument (`signal`, extra headers such as a trace ID) on every connector method so callers can set deadlines.

## Tests

- Unit tests against recorded fixtures with secrets, tokens and personal data removed.
- Resilience tests with a fake transport: 429 with `Retry-After`, 503 then 200, read timeout on POST (assert one side effect and the same idempotency key), 401 then refresh.
- One integration test against the provider's sandbox when it exists, run where sandbox credentials are available (for example a scheduled CI job), skipped cleanly elsewhere.
- Record and replay tests (HTTP recordings kept next to the tests) need three safeguards:
  1. Redact credentials before a recording is written to disk: a hook that runs before persisting rewrites headers, request bodies and response bodies with the provider's key format regex, replacing matches with a fixed placeholder. A recording that contains a live key is a leaked key.
  2. Match requests on all headers except those that vary: compare `Authorization` and `User-Agent` by presence only, so recordings replay with any test key and any client version.
  3. Make the mode explicit with one environment variable: replay by default (no network, fails if a recording is missing), `record` to refresh recordings against the sandbox, and a development mode that records only missing ones. CI always runs replay.
- Run the secret scanner over new recordings before committing them.
