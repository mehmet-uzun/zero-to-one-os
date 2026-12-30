# Consuming long-running job APIs

For providers where a request starts a job (media generation, model inference, exports, document processing) that finishes seconds to minutes later.

## Contents

- Pattern
- Synchronous window
- Polling
- Webhooks
- Cancellation
- Outputs

## Pattern

```
create job (with idempotency key, optional webhook)
  -> optional blocking window (provider holds the connection up to N seconds)
  -> if not terminal: poll with backoff, or wait for the webhook
  -> terminal state: succeeded | failed | canceled
  -> fetch outputs with a credential-free client (outbound-client.md, "URLs returned by the provider")
```

## Synchronous window

- Some providers accept a preference header (for example `Prefer: wait=N`, N at most 60 seconds) that makes the create call block until the job finishes or the window ends. Use it for short jobs to save a round trip.
- A blocking response is not necessarily terminal. When the window expires the job can still be `starting` or `processing`: check the status against the provider's terminal set, never assume "returned means done".
- Set your HTTP read timeout above the window (window plus a margin), otherwise your client times out first and retries the create call.
- Keep the window short for user-facing requests; for anything that can exceed it, return a job ID to the caller and finish asynchronously.

## Polling

- Terminal set comes from the docs (for example succeeded, failed, canceled); treat any other status, including unknown new ones, as "keep waiting" up to the deadline.
- Make the poll interval configurable (default 0.5 to 2 s), grow it with backoff for long jobs, and honor `Retry-After` and rate-limit headers on the poll endpoint.
- Always set an overall deadline; on expiry cancel the job if the provider supports it, then report a timeout.
- A failed job is a result, not a transport error: surface the provider's error message and logs as a typed domain error without retrying the same input blindly.

## Webhooks

- Prefer a webhook for long jobs in production; register it per job and filter events (for example only `completed`) to cut noise.
- Verify and deduplicate as in `webhook-receiver.md`; a polling loop and a webhook for the same job are fine only if both go through the same idempotent transition function.
- Keep a poll-based fallback with a long interval for lost deliveries.

## Cancellation

- Use the provider's cancel endpoint, not only your local abort: local cancellation stops waiting, the job keeps running and billing.
- Cancel on caller abort, deadline expiry and shutdown, and record the result; treat "already finished" as success.

## Outputs

- Output may be a string, a list, or a streamed iterator of chunks; handle each shape the docs list, and prefer streaming reads for large files.
- Output URLs can be short-lived or may arrive as `data:` URIs; download promptly, do not store the URL as a durable reference, and do not assume `https:`.
- Fetch with a client that carries no credentials unless the host is on the provider's allowlist.
