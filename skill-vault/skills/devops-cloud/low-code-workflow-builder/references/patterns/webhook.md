# Webhook processing pattern

Skeleton: `Webhook -> [Validate] -> [Transform] -> [Action] -> [Respond or Notify]`. Instant, event-driven.

## Webhook node

```
path: form-submit            # static; production URL <instance>/webhook/form-submit
httpMethod: POST
responseMode: onReceived     # immediate 200, workflow continues; or lastNode / Respond to Webhook node
```

The request is wrapped: `$json.headers`, `$json.params` (URL parameters such as `:id`), `$json.query` (`?token=`), and **`$json.body`** (the payload). Reading `{{$json.email}}` gives nothing; use `{{$json.body.email}}`. Webhook paths must be static: use `:param` URL parameters, never expressions. Do not use different hardcoded paths for dev and prod by editing the node; keep separate instances or a path set per environment.

## Validate early

- IF node: required fields present (`{{$json.body.email}}` is not empty AND `{{$json.body.name}}` is not empty); false branch returns 400 through a Respond to Webhook node.
- Or a Code node that throws on bad input, or Stop and Error.
- Sanitize and length-limit text you store or display.

## Respond

- `onReceived`: fire and forget, good for long jobs; the Respond node is ignored in this mode.
- `lastNode` or Respond to Webhook: set `responseMode` accordingly, then the Respond node returns `statusCode`, headers and a JSON body such as `{"status":"success"}`. Return an error response on the failure path too, or the caller hangs until timeout (default about 120 s).

## Authentication, strongest last

1. Shared token in a query parameter: simplest, weakest (appears in logs).
2. Header token: IF on `{{$json.headers['x-api-key']}}` equals your secret; keep the secret in credentials or an environment variable, not in the node text. The Webhook node's built-in Header Auth credential does this check for you; prefer it.
3. Signature verification for providers that sign payloads (payments, git hosts): HMAC the **raw** request body with the shared secret and compare to the signature header with a constant-time comparison. JSON re-serialization changes bytes, so enable the Webhook node's raw body option and compute over that. Reject on mismatch. Secrets come from an environment variable (if your instance allows `$env` in nodes) or a credential, never typed into code.
4. IP allow list in the Webhook node options for internal callers.

## Typical flows

- Form submission: Webhook -> IF valid -> database insert -> confirmation email -> team notification -> Respond.
- Payment or git-host event: Webhook -> verify signature -> IF event type -> update store -> notify. Be idempotent: providers retry, so look up the event id before acting.
- Chat command: Webhook -> parse `$json.body.text`, `user_id`, `channel_id` -> fetch -> format -> Respond immediately; do slow work after responding.
- Device data: Webhook -> extract readings -> insert -> IF over threshold -> alert.

## Errors

- Validation early exit with 400.
- Per-node continue-on-fail for non-critical notifications (never for the critical write).
- Separate Error Trigger workflow for alerts.

## Testing

1. Replace the Webhook with a Manual Trigger plus a Set node holding test data, finish the logic, then switch back.
2. `curl -X POST <test-url> -H 'Content-Type: application/json' -d '{"email":"test@example.com","name":"Test"}'` (the test URL works while the editor listens; the production URL needs an active workflow).
3. Test the error branches and the empty payload.

## Performance

- Large or slow jobs: respond immediately and queue (insert a row or message), process in a separate scheduled workflow.
- High volume: Execute Once where items are processed together, rate limit by caller, watch execution time.
- Callers rarely retry; implement retries on the caller side or queue for guaranteed processing.

## Checklist

- [ ] Descriptive path and HTTP method; response mode chosen
- [ ] Authentication added; HTTPS only
- [ ] Data read from `$json.body`; missing fields handled
- [ ] Error responses and an Error Trigger workflow
- [ ] Tested with curl, with invalid and empty input
