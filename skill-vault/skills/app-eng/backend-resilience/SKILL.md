---
name: backend-resilience
description: "Use for your own service's failure behavior under load: typed error model, retry with backoff and jitter, timeouts, circuit breaker, idempotency keys, rate limiting, caching and invalidation, distributed locks. TR: hata yönetimi, yeniden deneme, hız sınırı, önbellek, kilit."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Backend resilience

Make a service fail predictably and stay up under load: one typed error model mapped to the wire format at a single boundary, timeouts on every call, bounded jittered retries of transient failures at exactly one layer, circuit breakers, idempotency keys for unsafe operations, rate limits in a shared store, caches with explicit invalidation, and locks that cannot be held twice.

## When to use

- Designing an error hierarchy, a global error handler, or user-facing error messages for a backend.
- Adding timeouts, retries, backoff, circuit breakers or fallbacks around calls to your databases, caches and internal services.
- Making POST, PATCH or other side effects safe to retry with idempotency keys or natural keys.
- Adding rate limits or per-tenant quotas to your API.
- Adding a cache (cache-aside, write-through, stale-while-revalidate, two-level) and its invalidation, or fixing stampedes.
- Coordinating exclusive work across replicas with a distributed lock.

## When not to use

- Defining the HTTP error envelope, status codes or `Retry-After` contract itself: use the API contract design method; this method maps internal errors onto that contract.
- Integrating one third-party provider (its SDK, its rate limits, webhook signature checks): use the external API integration method.
- Job queues, workers, dead-letter queues and event delivery: use the async jobs and events method (it reuses the retry rules here).
- Frontend error boundaries or UI error states.
- Gateway, load balancer or service mesh configuration.

## Steps

1. **Discover what already exists.** Find the base error class, the global error handler, HTTP and database client wrappers, and every place retries already happen: client libraries, SDKs, service mesh, load balancer, queue redelivery, database driver. Write the list down; it decides step 4.
2. **Define one typed error model.** A base `AppError` with `code`, HTTP `status`, safe `message`, optional `details`, `retryable` flag and `cause`; subclasses for validation, unauthorized, forbidden, not found, conflict, rate limited, dependency unavailable and dependency timeout. Map errors to the wire format in one global handler; unknown errors become a generic 500 with no stack trace or internals. Keep a code-to-user-message catalog. Log the full error once, at the boundary, with a correlation ID. Use result types for expected domain failures and exceptions for the unexpected. Details: [references/errors.md](references/errors.md).
3. **Put a timeout on every network call.** Separate connect and total timeouts per dependency, all fitting inside the caller's request deadline; propagate the remaining deadline downstream so inner calls never outlive the request.
4. **Retry only transient failures, at one layer.** Retry timeouts, connection resets and 408, 429, 502, 503, 504 (500 only if the dependency documents it as transient); never validation, auth, not-found or conflict errors. Cap attempts (3 is a good default) and total time, use exponential backoff with full jitter, honor `Retry-After`, log every retry and count retries in metrics. Disable retries in every other layer found in step 1, or retry here not at all. Unsafe operations are retried only with an idempotency key. Details: [references/retries-idempotency.md](references/retries-idempotency.md); reference implementation: [scripts/resilience.py](scripts/resilience.py).
5. **Fail fast when a dependency is down.** Wrap slow or flaky dependencies in a circuit breaker (closed, open, half-open with a limited probe) that counts only dependency failures (timeouts, 5xx), not client errors, and raises a typed `DependencyUnavailable` error while open. Each retry attempt goes through the breaker, and the open error is not retryable, so an open breaker stops the retry loop immediately. Limit concurrent calls per dependency (bulkhead). Fall back to cached or default values only on non-critical paths and record every fallback in metrics.
6. **Make unsafe operations idempotent.** Accept an `Idempotency-Key` on POST and PATCH; store key, request fingerprint, status and response under a unique index scoped to the caller; replay the stored response for the same key and payload, reject a different payload (422) and a concurrent in-flight duplicate (409). The key is fixed when the intent is recorded and reused unchanged on every retry, including when calling downstream providers. For natural uniqueness, rely on a database unique constraint and map the conflict to 409 instead of checking first.
7. **Rate limit in a shared store.** Never use per-process counters. Key limits by API key or user, by tenant, and by client IP taken from a trusted proxy only. Respond 429 with `Retry-After` and rate-limit headers. Details and an atomic sliding-window script: [references/rate-limiting.md](references/rate-limiting.md).
8. **Cache with an invalidation plan.** Default to cache-aside with a TTL on every key; key names carry a schema version and the tenant; invalidate by deleting after the write commits; protect hot keys from stampedes (single-flight or early refresh); keep in-process L1 TTLs short. Details: [references/caching.md](references/caching.md).
9. **Lock only when a constraint cannot do the job.** Prefer database unique constraints, conditional updates, row locks or advisory locks. A key-value lock uses a random token, `NX` plus a TTL longer than the work, compare-and-delete release, and fencing tokens when correctness depends on it. Details: [references/locks.md](references/locks.md).
10. **Report partial failures.** Batch operations return per-item successes and failures instead of aborting on the first error or swallowing errors.

## Verification

Each item needs a passing automated test or a recorded fault-injection run:

- Error mapping: every `AppError` subclass produces its documented status, code and body; an unknown exception produces 500 with a generic message and the stack trace only in logs.
- Retry with a fake clock: transient, transient, success makes exactly 3 attempts; a permanent error makes 1; the total deadline is respected; `Retry-After` is honored.
- Circuit breaker: after the failure threshold calls fail fast without touching the dependency; after the reset timeout one probe is allowed; success closes, failure reopens.
- Idempotency: the same key twice gives one side effect and an identical response; same key with a different body gives 422; two concurrent requests with the same key give one success and one 409 or replay.
- Rate limit: request N+1 in the window gets 429 with `Retry-After`, also when the N requests were spread over two app instances.
- Cache: a read after a committed write returns the new value; 50 concurrent misses on one key cause one origin call.
- Lock: a second acquirer fails while the lock is held; release with a wrong token deletes nothing.
- `python3 scripts/resilience.py --self-test` passes.

## Pitfalls

- **Stacked retries.** Client library, SDK and mesh each retrying 3 times means up to 27 calls per request and an outage amplifier.
- **Retrying non-idempotent calls without a key** charges twice or creates duplicates.
- **A new idempotency key per attempt** defeats the protection; generate it once with the intent and persist it.
- **Check-then-insert** races under load; the unique constraint is the only reliable guard.
- **Per-process rate-limit counters** reset on deploy, split across replicas and fail open in serverless.
- **Reading `X-Forwarded-For` directly** lets clients pick their own IP; use the address your trusted proxy overwrote.
- **Keys without TTL** grow memory forever; full key listing (`KEYS *`) blocks the store, scan with a cursor instead.
- **Invalidating before the transaction commits** lets a concurrent reader re-cache the old value; delete after commit.
- **Shared cache keys for user- or tenant-specific data** leak data between users.
- **Swallowed errors** (`catch {}`, `except Exception: pass`) and **log-and-rethrow at every layer** (duplicate logs) both hide the real failure.
- **Fallbacks on critical paths** (payments, authorization) turn outages into silent wrong answers.
- **Lock TTL shorter than the work** lets two workers hold the "same" lock; renew or lengthen it, and fence writes when correctness matters.
- **Wall-clock time for breakers and backoff**; use a monotonic clock.
- **Retrying inside a database transaction** holds locks across sleeps; retry the whole unit of work outside it.

## Requirements

- No dependency for the method itself.
- Optional: a shared in-memory key-value store (the commands shown use the common RESP command set) for distributed rate limits, locks and the L2 cache; a relational database can serve rate limits and locks at lower throughput.
- `scripts/resilience.py`: Python 3.9+, stdlib only; importable reference implementation of retry with full jitter and deadline, `Retry-After` parsing and a circuit breaker. Run `python3 scripts/resilience.py --self-test`.

## References

- [references/errors.md](references/errors.md): error hierarchy and status table, TypeScript, Python and Go shapes, global handler, user message catalog, result types, logging rules, batch results.
- [references/retries-idempotency.md](references/retries-idempotency.md): retry classification, backoff math, where hidden retries live, timeouts and deadlines, circuit breaker and bulkhead, fallbacks, idempotency key table and flow, natural keys.
- [references/rate-limiting.md](references/rate-limiting.md): algorithms, keys, trusted client IP, fixed and sliding window implementations, headers, store outage policy.
- [references/caching.md](references/caching.md): patterns, key and TTL design, invalidation and its races, stampede control, two-level cache, stale-while-revalidate, content-hash caching, client-side conditional requests (`If-None-Match`, 304), eviction.
- [references/locks.md](references/locks.md): when to lock, database alternatives, safe acquire and release, renewal, fencing tokens.
