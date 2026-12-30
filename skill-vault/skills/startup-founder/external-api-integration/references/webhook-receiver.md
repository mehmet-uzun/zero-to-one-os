# Receiving provider webhooks

A webhook endpoint is a public, unauthenticated URL that changes your data. Treat every delivery as untrusted until verified, and design for duplicates, retries, delays and reordering.

## Contents

- Handler order
- Verification schemes
- Raw body per framework
- Replay protection
- Deduplication
- Asynchronous processing
- Event semantics
- Secret rotation
- Webhook or polling
- Local testing

## Handler order

1. Read the raw body bytes and the signature headers.
2. Verify the signature or secret token. On failure return 400 or 401 with no detail and log the attempt without the body.
3. Check the timestamp window if the scheme has one.
4. Parse the payload.
5. Insert the event ID into the dedupe table; if it already exists, return 2xx and stop.
6. Enqueue the event for processing (or process inline only if it is fast and idempotent).
7. Return 2xx quickly. Most providers time out within seconds and then retry with backoff.

## Verification schemes

| Scheme | Signed content | Header shape (varies by provider) |
|---|---|---|
| HMAC-SHA256 hex | raw body | `X-Signature: <hex>` or `sha256=<hex>` |
| HMAC-SHA256 base64 | raw body | `X-Signature: <base64>` |
| Timestamped HMAC | `"<timestamp>.<raw body>"` | `t=<ts>,v1=<hex>` or separate timestamp and signature headers |
| Standard Webhooks (id, timestamp, signature headers) | `"<id>.<timestamp>.<raw body>"` | `webhook-id`, `webhook-timestamp`, `webhook-signature` (base64, versioned, may hold several space-separated signatures); the secret usually carries a `whsec_` prefix; follow the library or docs for decoding it |
| Secret token | nothing; shared secret echoed back | `X-...-Secret-Token: <token>` set when registering the webhook |
| Asymmetric signature | raw body, sometimes with timestamp | public key published by the provider |

Use the provider SDK's verification helper when one exists (for the Standard Webhooks scheme, a maintained `standardwebhooks` library, passing the three header values and the raw body string; it throws on a bad signature or stale timestamp, so catch it and answer 400); otherwise implement the documented scheme exactly.

```python
import hashlib, hmac, time

def verify_timestamped(raw_body: bytes, timestamp: str, signature: str,
                       secrets: list[bytes], tolerance_s: int = 300) -> bool:
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    if abs(time.time() - ts) > tolerance_s:
        return False
    signed = timestamp.encode() + b"." + raw_body
    for secret in secrets:  # current and previous secret during rotation
        expected = hmac.new(secret, signed, hashlib.sha256).hexdigest()
        if hmac.compare_digest(expected, signature):
            return True
    return False
```

```typescript
import { createHmac, timingSafeEqual } from "node:crypto";

export function verifyHex(rawBody: Buffer, signature: string, secrets: string[]): boolean {
  const given = Buffer.from(signature.replace(/^sha256=/, ""), "hex");
  return secrets.some((secret) => {
    const expected = createHmac("sha256", secret).update(rawBody).digest();
    return expected.length === given.length && timingSafeEqual(expected, given);
  });
}

export function verifySecretToken(header: string | undefined, secret: string): boolean {
  if (!header) return false;
  const a = Buffer.from(header), b = Buffer.from(secret);
  return a.length === b.length && timingSafeEqual(a, b);
}
```

Signing secrets are credentials: store them like API keys, one per endpoint and environment, and never log them.

## Raw body per framework

| Framework | Get the unparsed bytes |
|---|---|
| Express | `app.post("/webhooks/acme", express.raw({ type: "application/json" }), handler)`; register before any global `express.json()` for that path |
| Fastify | `addContentTypeParser` with `parseAs: "buffer"` for the route, or a raw-body plugin |
| Next.js route handler | `await request.text()` before any JSON parsing |
| FastAPI or Starlette | `raw = await request.body()` |
| Flask | `request.get_data()` |
| Django | `request.body` (exempt the view from CSRF; the signature is the protection) |
| Go net/http | `io.ReadAll(http.MaxBytesReader(w, r.Body, limit))` |
| Spring | `@RequestBody byte[] body` or `String` without a converter that re-serializes |

Cap the body size, and never re-serialize parsed JSON to verify it.

## Replay protection

- Reject timestamps outside the provider's tolerance (commonly 300 seconds); keep server clocks synced.
- Deduplication (below) covers replays inside the window.
- Schemes without a timestamp rely on deduplication alone; never process the same event ID twice.

## Deduplication

```sql
CREATE TABLE webhook_events (
  provider     text        NOT NULL,
  event_id     text        NOT NULL,
  event_type   text        NOT NULL,
  received_at  timestamptz NOT NULL DEFAULT now(),
  processed_at timestamptz,
  PRIMARY KEY (provider, event_id)
);

-- Returns a row only for the first delivery
INSERT INTO webhook_events (provider, event_id, event_type)
VALUES ($1, $2, $3)
ON CONFLICT (provider, event_id) DO NOTHING
RETURNING event_id;
```

- Use the provider's event or delivery ID, not a hash of the body; bodies can differ between deliveries.
- Make the processing itself idempotent too (upserts keyed by the provider object ID), because processing can fail after the insert and be retried.
- Purge rows older than the provider's maximum retry period.

## Asynchronous processing

- Enqueue after the dedupe insert, in the same transaction if you use a transactional outbox (`async-jobs-events`).
- Failed processing goes to a retry queue and then a dead-letter queue with alerting; do not rely on the provider's redelivery as your retry mechanism.
- Keep the handler free of slow calls (other APIs, email, file generation).

## Event semantics

- **Ordering is not guaranteed.** For state-carrying events, fetch the current object from the provider API (or compare a version or `updated_at`) before applying.
- **Unknown event types** return 2xx and are logged, so new provider events do not cause retry storms.
- **Fulfillment** belongs in the handler for every success event, including delayed success (for example a "completed" event and a separate "asynchronous payment succeeded" event, each gated on the payment status). The browser redirect is a user-experience signal, not a fact.
- **Snapshot vs thin events.** Snapshot payloads are rendered in the endpoint's pinned API version; thin events carry only IDs and need a versioned API fetch.
- **Multi-account platforms.** When one endpoint receives events for many connected accounts, read the account field on every event and act on behalf of that account only.
- **Install and uninstall events** (app authorized or deauthorized) should store or clean up the account's data.

## Secret rotation

- Accept both the current and the previous secret during a rotation or endpoint cutover, then remove the old one.
- Some providers expose a rotate-signing-secret call per endpoint; read the docs for how the new secret is delivered, store it before you discard the old one, and keep both valid during the cutover.
- After a suspected leak, rotate immediately even if misuse is unconfirmed, then review delivery and request logs.

## Webhook or polling

| Use webhooks when | Use polling when |
|---|---|
| Production, near-real-time, high volume | Local development without a public URL (or use the provider's CLI forwarder) |
| Provider has asynchronous states that only events reveal | Provider offers no webhooks, or a reconciliation job backs up webhooks |

Never consume the same event stream by both methods at once. Some providers reject polling while a webhook is registered (for example HTTP 409), and running both double-processes events. A periodic reconciliation job that reads state, not the event stream, is fine.

Restrict subscribed event types to what the handler needs.

## Local testing

- Use the provider's CLI forwarder or a tunnel to deliver real sandbox events to `localhost`, or sign fixtures yourself with `scripts/webhook_sign.py` and POST them with `curl`.
- Trigger sandbox test events for each subscribed type before go-live.
- Test matrix: valid, tampered body, wrong secret, stale timestamp, duplicate delivery, unknown type, out-of-order pair, oversized body.
