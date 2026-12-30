---
name: external-api-integration
description: "Use when connecting to a third-party provider: writing a connector or outbound API client, receiving and verifying provider webhooks, handling provider rate limits, upgrading a vendor API/SDK version. TR: üçüncü taraf API entegrasyonu, webhook alma, sağlayıcı SDK yükseltme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# External API integration

Integrate a third-party provider the way the host repository already integrates providers: a layered outbound client that respects the provider's limits, an inbound webhook receiver that verifies every delivery and processes it exactly once, credentials proven against the right environment before any write, and version pins upgraded deliberately.

## When to use

- Adding a connector, provider, adapter or SDK wrapper for an external API (payments, email, messaging, CRM, issue tracker, storage, AI).
- Writing an outbound HTTP client that must survive the provider's rate limits, timeouts and partial outages.
- Receiving provider webhooks or callbacks: signature or secret-header verification, replay protection, deduplication, asynchronous processing.
- Deciding between webhooks and polling for a provider's events, or moving fulfillment from a redirect page to a webhook.
- Upgrading a provider's API version, SDK major version or webhook endpoint version.
- Consuming a job-style API (start a job, wait or poll for the result, fetch output files).

## When not to use

- Designing your own public API, its contract, or the webhooks your service sends to others: use `api-contract-design` (its async-events reference covers outbound webhook signing).
- Retry, timeout, rate-limit or idempotency behavior of your own service under load, independent of a provider: use `backend-resilience`.
- Queue, worker and outbox mechanics behind the webhook handler: use `async-jobs-events`.
- User login, sessions or your own OAuth server: use `backend-access-control`.
- Secret store setup, rotation policy or secret scanning across the whole repo: use `secrets-management`.
- Connecting an MCP server to the harness: use `mcp-connection-auth`.
- Only looking up a library's or provider's documentation: use `library-docs`.

## Steps

1. **Read the provider's current documentation before writing code.** Fetch the canonical pages for the endpoints, auth, limits, webhooks and versioning you will touch (use `library-docs` or the provider's docs site, `llms.txt` or changelog). Training data goes stale: endpoint paths, field names, units and SDK signatures change between versions. Record the doc URL and the API version you built against next to the connector. If the docs cannot be reached, say so and mark every assumption as unverified instead of coding from memory.
2. **Learn the house style from at least two existing connectors.** Map file layout, abstraction boundaries, config model and validation, auth handling, retry and pagination conventions, error types, registry or discovery wiring, test fixtures and naming. Follow the newest pattern if the repo has an old and a current one. Never introduce a second integration architecture next to an existing one; if the repo has no integration yet, use the layered layout in Step 5.
3. **Narrow the surface to what the repo needs.** Write a short table before coding:

   | Item | Decision |
   |---|---|
   | Auth flow | API key, OAuth client credentials, OAuth authorization code + PKCE, mTLS, signed requests |
   | Entities and operations | Only the reads and writes the feature uses |
   | Limits | Documented rate limits, payload and field size limits, batch sizes |
   | Pagination | Cursor, page token, offset, link header |
   | Events | Webhook, polling, or both (never both on the same stream, see Pitfalls) |
   | Environments | Sandbox or test mode available, how a credential selects its environment |
   | Pinned versions | API version header or parameter, SDK version, webhook endpoint version |

4. **Handle credentials and environments before any call.**
   - Load secrets from the platform's secret store, or environment variables when no store exists; never from source, committed env files or client-side and mobile code. Validate required configuration at startup and fail fast.
   - Prefer the narrowest credential the provider offers (restricted or scoped key, minimal OAuth scopes), one per service and per environment, so one leak has a small blast radius.
   - For an OAuth authorization-code connection, use PKCE and a unique, unguessable `state` per request, verified in the callback before exchanging the code. Store refresh tokens encrypted, per connected account.
   - Keep provider credentials on the server. Proxy client calls through your backend; if a client must call the provider directly, use the provider's short-lived, resource-scoped tokens. Never expose environment variables through debug endpoints or error pages.
   - Before the first write, prove which environment the credential targets with a read-only call (an account, `whoami` or "me" endpoint) and get separate, explicit confirmation for writes against anything that is not a sandbox. Repeat this for every provider a workflow writes to.
   - Non-production environments must never reach real recipients or real money: route to the provider's sandbox, test mode or capture inbox (for email, a capture inbox that never delivers).
   - Never log keys, tokens, signing secrets or `Authorization` headers; never echo them in error messages. Add the repo's secret scanner to pre-commit with the provider's documented key formats, and treat any live-format key found in code as an incident: rotate first, then clean history.
5. **Build the outbound client in layers**, using the repo's equivalents (details and code in [references/outbound-client.md](references/outbound-client.md)):
   - config and schema: base URL (HTTPS only), timeouts, credentials reference, pinned API version;
   - transport: raw HTTP calls, auth header, version header, tracing headers, connect and read timeouts;
   - manager: request and response mapping to your own types, provider errors mapped to typed domain errors, pagination;
   - resilience: retries with exponential backoff and full jitter only on retryable failures, honoring `Retry-After` and `RateLimit` headers or the provider's documented wait field before any fixed schedule; client-side throttling below the documented limit; circuit breaker or bulkhead only if the repo already uses them;
   - connector entrypoint and registration, so the integration is discoverable the same way as the others.

   Fetch URLs that come back in provider responses with a credential-free client, adding the provider's auth header only for allowlisted hosts (see the reference). For job-style APIs follow [references/long-running-jobs.md](references/long-running-jobs.md): bounded blocking window, then poll or webhook, cancel through the provider.

   For non-idempotent writes (POST, PATCH) that may be retried, send an idempotency key: generate it once per logical operation, store it with the local record, and resend it unchanged on every retry. A key regenerated per attempt defeats deduplication.
6. **Receive webhooks safely** (patterns and code in [references/webhook-receiver.md](references/webhook-receiver.md)):
   - read the raw request body; verify the signature over those exact bytes with a constant-time comparison, or compare the provider's secret-token header, before parsing or doing anything else;
   - enforce the provider's timestamp tolerance (commonly 5 minutes) to block replays; reject failures with 400 or 401 and no detail;
   - deduplicate by the provider's event ID with a unique constraint, so redelivery causes no second side effect;
   - acknowledge with 2xx quickly and process asynchronously (`async-jobs-events`); providers retry slow or failed deliveries;
   - accept unknown event types with 2xx and a log line; for out-of-order events, re-read the object from the API instead of trusting payload order;
   - do fulfillment and state changes in the webhook handler for every success event, including delayed or asynchronous success, never on the browser's redirect or success page. When the provider has asynchronous states, webhooks are required, not optional;
   - IP allowlists are defense in depth only, never a replacement for signature verification.
7. **Upgrade provider versions deliberately** ([references/provider-upgrade.md](references/provider-upgrade.md)): pick the target from the user or current docs and state the source; compare it with every pin (SDK, client configuration, per-request overrides, webhook endpoints); never move a pin backwards or from stable to preview unless asked; when a webhook endpoint version cannot be changed, create a new endpoint, accept both signing secrets during cutover, then disable the old endpoint.
8. **Validate against the house pattern.** The new connector should look obvious next to the existing ones. Add tests in the repo's style: unit tests with sanitized recorded fixtures, webhook tests for valid, tampered, stale and duplicate deliveries, and one sandbox integration test when the provider offers a sandbox. Update docs or examples if the repo keeps them for integrations.

## Verification

Done means each row below has a passing test or a recorded run, presented as a scenario table:

```
Integration test: <provider> <operation or webhook>

| Scenario | Expected | Actual | Time | Result |
|---|---|---|---|---|
| Read call with valid sandbox credential | 200, mapped to domain type | | | |
| Invalid credential | typed auth error, no retry, no secret in log | | | |
| 429 with Retry-After: 2 | waits >= 2 s, then succeeds | | | |
| Timeout on POST, then retry | one side effect (same idempotency key) | | | |
| Webhook, valid signature | 2xx, processed once | | | |
| Webhook, body changed after signing | 400 or 401, nothing processed | | | |
| Webhook, timestamp outside tolerance | rejected | | | |
| Same event delivered twice | second delivery is a no-op | | | |
| Unknown event type | 2xx, logged, ignored | | | |

Pass: <N>/<total>
Failures: <list>
```

- Exercise the receiver locally with signed fixtures; [scripts/webhook_sign.py](scripts/webhook_sign.py) signs and verifies HMAC-SHA256 payloads (secret read from an environment variable):

  ```bash
  SKILL_DIR=<directory containing this SKILL.md>
  python3 "$SKILL_DIR/scripts/webhook_sign.py" --selftest
  export WEBHOOK_SECRET=<local test secret, never a production secret>
  TS=$(date +%s)
  SIG=$(python3 "$SKILL_DIR/scripts/webhook_sign.py" sign --secret-env WEBHOOK_SECRET \
        --body-file tests/fixtures/event.json --scheme timestamped --timestamp "$TS" --print signature)
  curl -sS -o /dev/null -w '%{http_code}\n' -X POST http://localhost:8000/webhooks/acme \
    -H 'Content-Type: application/json' -H "X-Acme-Timestamp: $TS" -H "X-Acme-Signature: $SIG" \
    --data-binary @tests/fixtures/event.json
  ```

  Match the header names and scheme to the provider's documentation (`--scheme hex|base64|timestamped`, `--prefix sha256=`).
- Prove environment safety: the read-only environment check ran and its result is in the log, and non-production config points at the sandbox or capture endpoint.
- Search the diff for secrets with the repo's scanner; nothing found.
- List the files you wrote or changed (`git status --short`) and confirm each one exists and is wired into the registry or router.
- If live verification against the provider was not possible, report the integration as "unverified against the provider", not as done.

## Pitfalls

- **Coding from vendor docs alone.** Starting from the provider's quickstart instead of the repo's connectors produces a second architecture. Start from the repo, then fill details from docs.
- **Stopping at transport.** A client without registry wiring, config validation, tests and docs is not an integration.
- **Parsed body for signature checks.** Frameworks that parse JSON first change whitespace and key order; verify over the raw bytes.
- **Plain `==` on signatures.** Use a constant-time comparison; check lengths first where the API requires equal lengths.
- **Fulfillment on the success page.** Users close tabs and asynchronous payment or delivery methods succeed later; only the webhook is reliable.
- **Webhook and polling at once.** Some providers reject polling while a webhook is set (for example HTTP 409), and running both double-processes events.
- **Fixed backoff on 429.** Ignoring `Retry-After` or the provider's wait field prolongs throttling and can get the credential suspended.
- **Retrying non-idempotent writes without a stable key.** Duplicate charges, messages or tickets.
- **Treating 2xx as done.** Ingestion and batch endpoints often answer 2xx for "accepted"; events that match no configured metric or rule are stored but never applied. Check the downstream effect, not only the status code.
- **Unit mix-ups.** Money in minor units (cents) or whole units, timestamps in seconds or milliseconds, rates per second or per minute: take each from the docs page, not memory.
- **Field and payload limits found in production.** Callback data, metadata, line items and attachment sizes have provider limits; validate before sending.
- **Assuming ID formats.** Store provider IDs as opaque, case-sensitive strings with room to grow (up to 255 characters); never parse or narrow them.
- **One credential everywhere.** A shared key across environments or services turns a staging leak into a production incident.
- **Credentialed fetch of response URLs.** An SDK or client whose shared HTTP client carries your `Authorization` header sends it to whatever host the response names; a model- or user-influenced URL becomes a token leak.
- **Recordings with live keys.** Record and replay fixtures must be redacted before they are persisted, and matched with auth headers compared by presence only.
- **Cancellation read as failure.** An aborted call has no provider status; do not retry it, count it against a breaker or match it by message text.
- **Blocking window treated as done.** A "wait" response can still be non-terminal; check the status.
- **Unverified email domains.** Production email sending before SPF, DKIM and DMARC are verified fails silently or lands in spam.

## Requirements

- An account with the target provider and a credential for it, ideally a sandbox or test-mode credential; this is inherent to the integration, the skill itself needs nothing paid.
- `python3` 3.10 or newer (standard library only, no network) for `scripts/webhook_sign.py`.

## References

- [references/outbound-client.md](references/outbound-client.md): layered client, retry decision table, backoff and rate-limit header parsing, pagination, error mapping, logging, provider-agnostic send interface, response-URL safety, record and replay tests.
- [references/webhook-receiver.md](references/webhook-receiver.md): signature schemes, raw-body handling per framework, replay window, deduplication table, async processing, local testing.
- [references/long-running-jobs.md](references/long-running-jobs.md): blocking window, polling, webhook completion, cancellation and output handling for job-style APIs.
- [references/provider-upgrade.md](references/provider-upgrade.md): version targets, pin inventory, changelog review, webhook endpoint cutover with two secrets, rollback.
- [scripts/webhook_sign.py](scripts/webhook_sign.py): sign and verify HMAC-SHA256 webhook payloads for local tests.
