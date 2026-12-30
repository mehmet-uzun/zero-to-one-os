# Security checklist and test matrix

## Contents

- PCI scope notes
- Security checklist
- Test to live checklist
- Test scenarios
- Agent-initiated payments

## PCI scope notes

- Card data entered into provider-hosted pages or elements never reaches your servers; that is the main lever to shrink scope.
- The applicable self-assessment level depends on the exact integration (hosted page, embedded element that loads from the provider, or fields on your own page) and on the current standard. Describe the data flow in the deliverable and let the owner confirm the level; do not assert it.
- Any server code that sees a card number or security code, even in logs, error reports, analytics or support tooling, changes the answer. Search for it explicitly.

## Security checklist

- [ ] Card number and security code fields never appear in your code, logs, error tracker, analytics events or database (search for the field names and for 13 to 19 digit patterns in logs).
- [ ] Amount, currency and price are computed server-side; the client sends only identifiers.
- [ ] Provider secret keys and signing secrets come from environment variables or a secret store; `.env.example` holds placeholders only.
- [ ] Publishable (client) keys and secret (server) keys are not mixed; the client bundle contains no secret key.
- [ ] Webhook endpoint verifies the signature over the raw body with the correct per-endpoint, per-mode secret and enforces the timestamp tolerance.
- [ ] Every payment-creating and refund call carries a stored idempotency key.
- [ ] Authentication (3DS or equivalent) is not bypassed for any region that needs it.
- [ ] API version and SDK release are pinned.
- [ ] Authorization: a customer can only create, view or refund their own orders; refunds need an operator role.
- [ ] Rate limiting on endpoints that create payment objects (card testing abuse).
- [ ] Logs carry IDs and statuses, not full payment objects or personal data.

## Test to live checklist

1. Same code path in both modes; only keys, webhook secrets and the endpoint registration differ.
2. A live webhook endpoint is registered with its own secret, over HTTPS, subscribed to the needed events only.
3. Live keys are loaded from the production secret store by the owner; nobody pastes them into chat, tickets or source.
4. First live transaction is a small real payment performed by a human, followed by a refund, with the ledger and webhook logs checked.
5. Monitoring and alerts exist for webhook failures, reconciliation mismatches and dispute notifications before launch.

## Test scenarios

Use the provider's published test values and test clocks or simulators for time-based flows.

| Group | Scenarios |
|---|---|
| Payment | success; decline with each decline category you handle; insufficient funds; authentication required then completed; authentication failed |
| Idempotency | create retried after a simulated timeout; same key with a changed amount (expect the provider error, surfaced as a bug) |
| Webhooks | duplicate delivery; out-of-order pair; stale timestamp; tampered body; unknown event type |
| Subscription | trial start and end; successful renewal; failed renewal then recovery; failed renewal to final action; plan upgrade and downgrade with proration; cancel at period end |
| Refund | partial; full; second refund over the remaining amount (must be rejected locally); refund failure event |
| Dispute | opened; evidence submitted; won; lost |
| Money | zero-decimal and three-decimal currencies; rounding on proration and tax |

## Agent-initiated payments

Providers are starting to offer tokens that let software agents pay on a user's behalf. Treat them as a forward-looking option: confirm the current docs, keep the same intent-based flow, server-side amounts, human approval for new spend limits, and the gates in the main skill. Default to the proven flows for anything shipping now.
