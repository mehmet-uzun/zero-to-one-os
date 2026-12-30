# Timeouts, retries, circuit breakers and idempotency

## What to retry

| Failure | Retry? |
|---|---|
| Connect timeout, read timeout, connection reset, DNS temporary failure | yes |
| 408 Request Timeout, 429 Too Many Requests | yes, after `Retry-After` if present |
| 502, 503, 504 | yes |
| 500 | only if the dependency documents it as transient |
| 400, 401, 403, 404, 409, 422 | no (bugs, bad input, auth, state) |
| `ValueError`, `TypeError`, null dereference | no (programmer errors) |
| Business rule violation, payment declined | no |

Unsafe methods (POST, PATCH, non-idempotent RPCs) are retried only when the request carries an idempotency key the server honors.

## Backoff

Exponential backoff with full jitter spreads retries and avoids synchronized retry storms:

```text
delay(attempt) = random(0, min(cap, base * 2^(attempt - 1)))     attempt = 1, 2, ...
if Retry-After present: delay = max(delay, retry_after)
stop when attempts == max_attempts or now + delay > deadline
```

Defaults: `base` 200 ms, `cap` 10 s, 3 attempts for user-facing requests (total deadline about 10 s); background work may use 5 attempts and a 60 s deadline. `Retry-After` is either delta seconds or an HTTP date; rate-limit headers may carry the window reset in their own parameter (see rate-limiting.md). If the server asks to wait longer than the remaining deadline, stop and surface a typed error instead of sleeping.

TypeScript:

```typescript
export interface RetryOptions {
  maxAttempts?: number; baseMs?: number; capMs?: number; deadlineMs?: number;
  retryIf: (error: unknown) => boolean;              // classification from the table above
  retryAfterMs?: (error: unknown) => number | undefined;
  onRetry?: (info: { attempt: number; delayMs: number; error: unknown }) => void;
}

export async function withRetry<T>(fn: (signal: AbortSignal) => Promise<T>, o: RetryOptions): Promise<T> {
  const { maxAttempts = 3, baseMs = 200, capMs = 10_000, deadlineMs = 10_000 } = o;
  const start = performance.now();
  for (let attempt = 1; ; attempt++) {
    const remaining = deadlineMs - (performance.now() - start);
    const signal = AbortSignal.timeout(Math.max(1, remaining));   // never outlive the deadline
    try {
      return await fn(signal);
    } catch (error) {
      if (attempt >= maxAttempts || !o.retryIf(error)) throw error;
      const jitter = Math.random() * Math.min(capMs, baseMs * 2 ** (attempt - 1));
      const delayMs = Math.max(jitter, o.retryAfterMs?.(error) ?? 0);
      if (performance.now() - start + delayMs >= deadlineMs) throw error;
      o.onRetry?.({ attempt, delayMs, error });
      await new Promise((r) => setTimeout(r, delayMs));
    }
  }
}
```

Python with a library (`tenacity`):

```python
from tenacity import retry, retry_if_exception_type, stop_after_attempt, stop_after_delay, wait_exponential_jitter

TRANSIENT = (ConnectionError, TimeoutError, DependencyUnavailableError)

@retry(retry=retry_if_exception_type(TRANSIENT),
       stop=stop_after_attempt(3) | stop_after_delay(10),
       wait=wait_exponential_jitter(initial=0.2, max=10),
       reraise=True)
def fetch_profile(user_id: str) -> dict:
    return client.get(f"/profiles/{user_id}", timeout=(1.0, 3.0)).json()
```

A dependency-free version with `Retry-After` support and a fake-clock self-test is in `scripts/resilience.py`.

## Retry at exactly one layer

| Hidden retry source | What to check |
|---|---|
| HTTP client library or SDK | Default retry count and which methods it retries |
| Service mesh, sidecar, load balancer | Route retry policy and per-try timeout |
| Database driver or pool | Reconnect and statement retry behavior |
| Queue or job runner | Redelivery after failure or visibility timeout |
| Caller of your API | Their retries plus yours multiply |

Pick one layer (usually the outermost one that knows whether the operation is safe to repeat) and disable the others. Retries multiply: 3 layers of 3 attempts produce 27 calls.

## Timeouts and deadlines

- Every outbound call has a connect timeout (short, around 1 s) and a total timeout sized from the dependency's p99 plus margin.
- The request has a deadline; inner calls get `min(own timeout, remaining deadline)`. Propagate the deadline in a header or context object to downstream services.
- Long-running work does not belong in a request; move it to a background job.
- Never retry inside a database transaction; retry the whole unit of work.

## Circuit breaker

| State | Behavior | Transition |
|---|---|---|
| Closed | Calls pass; dependency failures counted | `failure_threshold` consecutive failures (or failure rate over a window) opens |
| Open | Calls fail immediately with `DependencyUnavailableError` | After `reset_timeout`, half-open |
| Half-open | A limited number of probe calls pass | Probe success closes; any failure reopens |

Rules:

- Count only failures that indicate dependency health (timeouts, connection errors, 5xx); a 404 or 422 is a healthy dependency answering.
- Use a monotonic clock; one breaker per dependency (and per tenant if one tenant's traffic can trip it).
- Export state changes as metrics and logs; an open breaker should page if it stays open.
- Wrap each attempt in the breaker (retry outside, breaker inside: `retry(lambda: breaker.call(fn))`) and classify the breaker's open error as non-retryable, so every attempt is counted and an open breaker ends the retry loop at once instead of sleeping through backoff.
- Bulkhead: cap concurrent in-flight calls per dependency (semaphore or separate pool) so one slow dependency cannot exhaust all workers.

## Observability of the resilience layer

- Propagate the trace context (W3C `traceparent`) and the correlation ID on every attempt, not only the first.
- Record each retry (attempt number, delay, error class), timeout and breaker transition as span events and as correlated structured logs, so a slow request shows where its time went.
- Metrics per dependency: attempts per call, retry rate, timeout rate, breaker state, fallback count. A rising retry rate is an early outage signal even while calls still succeed.

## Fallbacks

- Allowed on non-critical paths: recommendations, avatars, counters, non-essential enrichments. Return cached or default values and emit a `fallback_used` metric.
- Not allowed where a wrong answer is worse than an error: payments, authorization, inventory reservations, anything that writes.
- A fallback chain (`primary`, then secondary provider, then cache, then default) still logs each failure once.

## Idempotency keys

Flow for `POST` with `Idempotency-Key` (IETF draft "The Idempotency-Key HTTP Header Field"):

```sql
CREATE TABLE idempotency_keys (
  scope         text        NOT NULL,           -- tenant or API client; keys never cross callers
  key           text        NOT NULL,
  request_hash  bytea       NOT NULL,           -- hash of method, path and canonical body
  status        text        NOT NULL CHECK (status IN ('in_progress', 'completed')),
  response_code int,
  response_body jsonb,
  created_at    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (scope, key)
);
```

```text
row = INSERT ... (scope, key, hash, 'in_progress') ON CONFLICT DO NOTHING RETURNING *
if row inserted:
    run the operation (local writes in the same transaction where possible)
    UPDATE row SET status = 'completed', response_code, response_body
    return response
existing = SELECT ... WHERE scope = ? AND key = ?
if existing.request_hash != hash:      return 422  (key reused with a different payload)
if existing.status == 'in_progress':   return 409  with Retry-After: 1
return existing.response_code, existing.response_body       (replay, byte for byte)
```

- Expire keys after 24 hours to 7 days with a cleanup job; document the window.
- If the operation fails with a retryable error, delete the row (or mark it failed) so the client's retry can run; store final 4xx outcomes so they replay.
- Clients send POST and PATCH retries with the same key automatically; generate the key once per user intent.

### External side effects

When the side effect is a call to another system, close both crash windows:

```text
export = create_or_find(idempotency_key = derive_key(invoice))   # unique index on the key
if export.completed_at: return export                             # done before, nothing to do
receipt = provider.export(invoice, idempotency_key = export.idempotency_key)
mark_completed(export, receipt.id)
```

The unique row guards the window before the remote call; passing the same key to the provider guards the window after it (a crash between the provider call and `mark_completed` resolves to one export on the next attempt).

### Key generation

- Fix the key when the intent or event is recorded and resend it unchanged on every retry: a UUID stored with the event, or a value derived from the source record (`invoice-export-{invoice_id}-{invoice_version}`).
- A key regenerated per attempt defeats deduplication.
- Derived keys must change when the intent changes (include a version or `updated_at`).

### Natural idempotency without keys

- Unique constraints plus conflict mapping: insert, catch the unique violation, return 409 (or the existing resource). Application-level "check then insert" races under concurrency.
- Upserts: `INSERT ... ON CONFLICT (natural_key) DO UPDATE`.
- Conditional state transitions: `UPDATE orders SET status = 'shipped' WHERE id = $1 AND status = 'processing'`; zero rows updated means already done.
- PUT and DELETE are idempotent by definition if implemented as "set state" rather than "apply delta".
