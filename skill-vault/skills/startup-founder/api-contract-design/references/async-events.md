# Event and webhook contracts (AsyncAPI)

Events, commands and outbound webhooks are contracts too. Document them in AsyncAPI 3.0 (or JSON Schema per message when the repo has no AsyncAPI tooling) and apply the same change protocol as HTTP APIs. Implementing the publisher, outbox or consumer belongs to `async-jobs-events`; receiving a third-party provider's webhooks belongs to `external-api-integration`.

## Minimal AsyncAPI 3.0 document

```yaml
asyncapi: 3.0.0
info:
  title: Acme Order Events
  version: 1.0.0
channels:
  orderPaid:
    address: orders.paid.v1
    messages:
      orderPaid:
        $ref: '#/components/messages/OrderPaid'
operations:
  publishOrderPaid:
    action: send
    channel:
      $ref: '#/channels/orderPaid'
    messages:
      - $ref: '#/channels/orderPaid/messages/orderPaid'
components:
  messages:
    OrderPaid:
      name: OrderPaid
      headers:
        type: object
        required: [eventId, occurredAt, schemaVersion]
        properties:
          eventId:       { type: string, format: uuid }
          occurredAt:    { type: string, format: date-time }
          schemaVersion: { type: integer, minimum: 1 }
      payload:
        type: object
        required: [orderId, total, currency]
        properties:
          orderId:  { type: string }
          total:    { type: integer, minimum: 0, description: Smallest currency unit }
          currency: { type: string, pattern: '^[A-Z]{3}$' }
```

## Envelope

Every message carries, in headers or a fixed envelope:

| Field | Purpose |
|---|---|
| `eventId` | Unique per event; consumers deduplicate on it |
| `type` | Stable name, past tense for facts (`order.paid`), imperative for commands |
| `occurredAt` | When the fact happened, RFC 3339 UTC |
| `schemaVersion` | Payload version for tolerant parsing |
| `subject` or partition key | Entity the event is about; defines ordering scope |
| `traceparent` | Trace propagation |

The CloudEvents attribute set is a ready-made option when the repo has no envelope yet.

## Delivery semantics to state in the contract

- Delivery guarantee: assume at-least-once; consumers must be idempotent by `eventId`.
- Ordering: only within one partition or subject key; say which key.
- Retention and replay window, retry schedule, dead-letter behavior.
- Payload size limit; large data goes by reference (an ID or a signed URL), not inline.

## Evolution rules

- Consumers are tolerant readers: ignore unknown fields, handle unknown enum values.
- Additive, optional fields only within a version. A changed meaning is a new event type or a new major channel (`orders.paid.v2`), published side by side until consumers migrate.
- Never repurpose a field or an event name.

## Outbound webhooks

Document each webhook as an AsyncAPI `send` operation with its payload schema, plus:

1. **Signature.** Sign `timestamp + "." + raw_body` with HMAC-SHA256 and a per-subscriber secret; send the timestamp and signature in headers (for example `Webhook-Timestamp` and `Webhook-Signature: v1=<hex>`).
2. **Verification steps for receivers** (publish them): read the raw body before any JSON parsing, recompute the HMAC, compare in constant time, reject timestamps older than a tolerance (for example 5 minutes) to stop replays, then deduplicate on the event ID.
3. **Secret rotation.** Allow two active secrets during rotation and sign with both or include both signatures.
4. **Retries.** State the retry schedule (exponential backoff), which receiver status codes count as success (2xx), and when delivery is abandoned.
5. **Ordering.** Do not promise ordering; include `occurredAt` and a resource version so receivers can discard stale updates.
