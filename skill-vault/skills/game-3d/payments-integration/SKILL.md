---
name: payments-integration
description: "Use when adding or changing payment collection: checkout, card or wallet payments, subscriptions, trials, refunds, disputes, SCA/3DS, PCI scope. TR: ödeme entegrasyonu, abonelik, iade, itiraz, 3D Secure, kart verisi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Payments integration

Collect money through a payment provider's hosted, tokenizing components and intent-based APIs, so card data never touches your servers, strong customer authentication triggers by itself, and every state change comes from a verified webhook. A mistake here costs real money, so some steps stop for a human.

## When to use

- Adding one-time checkout, saved payment methods, subscriptions, trials, plan changes, metered billing or a marketplace payout flow.
- Handling failed renewals (dunning), refunds, disputes and chargebacks.
- Reviewing an existing payment flow for PCI scope, SCA/3DS, idempotency or test-to-live readiness.
- Choosing between a provider-hosted checkout page and an embedded payment form.

## When not to use

- Webhook signature verification, raw-body handling, deduplication, outbound client retries and provider version upgrades: use `external-api-integration`; this skill only adds the payment-specific events and decisions on top.
- Retry, timeout and idempotency behavior of your own endpoints: use `backend-resilience`.
- Queue, outbox and worker mechanics behind the event handler: use `async-jobs-events`.
- Storing or rotating API keys and signing secrets, secret scanning: use `secrets-management`.
- Pricing models, paywall copy, cancel-flow and dunning email design: use the marketing skills (`mkt-pricing-strategy`, `mkt-churn-prevention`); this skill covers only the technical event handling.
- Legal terms (refund policy, privacy clauses): ask the legal owner; code cannot settle them.

## Human approval gates

Stop and get explicit confirmation in chat before you:

- use or request a live-mode key, live signing secret or any production credential (confirm it comes from secret storage or environment variables, never source);
- write any code path that logs, stores or transmits a raw card number or security code, even temporarily or for debugging;
- state a PCI SAQ level (A, A-EP, D) before you know how card data actually flows through the system;
- skip or hardcode-bypass strong customer authentication for customers in regions that require it;
- change idempotency-key logic, webhook verification, refund logic or dispute handling in a way that could produce duplicate charges or double refunds.

Do not run live-mode calls, real charges or real refunds yourself. Give the human the exact command or dashboard action instead.

## Steps

1. **Scope the flow before writing code.** Ask or infer, and write down: provider; one-time vs recurring; currencies and customer regions (decides SCA exposure); new integration or a change to an existing one; whether the flow touches raw card data (the answer should be no). If a payment integration exists, read its routes, webhook handler, environment usage and tests first and extend that pattern.
2. **Read the provider's current documentation** for the exact objects, events and API version you will use (`library-docs`). Provider-specific behavior (retry schedules, event names, new agent-initiated payment features) changes often; mark anything you could not confirm as unverified.
3. **Choose the checkout shape**:

   | Situation | Use |
   |---|---|
   | Fastest path, least PCI scope, standard UX acceptable | Provider-hosted checkout page |
   | Branded in-page form, still no card data on your servers | Provider's embedded element (hosted fields, iframe) |
   | Custom card inputs posting to your server | Not acceptable; it puts you in the heaviest PCI scope |
   | Repeat or off-session charges | Save the method with a setup intent (or equivalent) during an authenticated session |

   Use hosted fields or elements to keep card data off your servers. Whether that qualifies for a given SAQ level depends on the exact integration and the current PCI criteria; do not promise a level (see gates).
4. **Use intent-based flows**, not a raw "charge this card" call. An intent object carries the amount, currency, customer and status; the client confirms it, and the provider triggers the 3DS challenge when the issuer or region requires it. Handle the intermediate statuses (requires action, processing) explicitly in the UI and in the handler. Never hardcode a skip of authentication.
5. **Persist before you call.** Create the local order or payment record first, with a unique idempotency key stored on it; send that key on every create call and every retry. The same key with different parameters is an error by design: treat it as a bug in your code, never suppress it. Details and schema in [references/order-and-idempotency.md](references/order-and-idempotency.md).
6. **Drive state from webhooks.** Fulfillment, entitlement changes and ledger entries happen only in the verified webhook handler (`external-api-integration` Step 6), for every success event including delayed methods; the browser redirect only shows a pending or thank-you page. Subscribe to the payment, invoice, subscription, refund and dispute events in [references/events-and-lifecycle.md](references/events-and-lifecycle.md) and re-read the object from the API when ordering matters.
7. **Handle the unhappy paths in code, not in the dashboard**: declined and failed payments (show an actionable message, keep the order open), partial and full refunds (idempotent, reconciled against the original charge), disputes (freeze fulfillment, collect evidence before the deadline, record the outcome), currency and rounding (integer minor units, per-currency exponent from the docs), reconciliation (daily job comparing provider reports with your records).
8. **Pin and separate environments.** Pin the API version and SDK release explicitly; a dashboard default can change payload shapes without notice. Keep separate test and live keys and webhook secrets per environment, documented as placeholders in `.env.example`. Move from test to live by changing keys and secrets only, never by branching code paths; the live switch is a human step (gates).
9. **Finish with the security checklist** in [references/security-and-test-matrix.md](references/security-and-test-matrix.md) and report it as part of the deliverable: SAQ claim (or "not asserted"), no raw card data confirmed by search, secrets via environment only, API version pinned, SCA handling notes, scenarios tested.

## Verification

Done means a recorded run in test mode (provider's published test values, never real cards), as a table:

| Scenario | Expected | Result |
|---|---|---|
| Successful payment | Order paid once, fulfillment from webhook | |
| Payment needing 3DS | Pending until confirmed, then paid | |
| Declined card | Order stays open, user sees an actionable message | |
| Create call retried after a timeout | One charge (same idempotency key) | |
| Webhook delivered twice | Second delivery is a no-op | |
| Webhook with a bad signature | Rejected, nothing changes | |
| Full and partial refund | Ledger matches the provider, no double refund | |
| Failed renewal then recovery | Access follows the retry and grace policy | |
| Dispute opened | Fulfillment frozen, evidence task created | |

Also: a repo search for card-number and security-code field names finds nothing that is logged or persisted; the secret scanner is clean; test and live configuration differ only in credentials. If the flow could not be run against the provider's test mode, report it as "unverified against the provider".

## Pitfalls

- **Fulfilling on the redirect or success page.** Asynchronous methods and closed tabs break it; only the webhook is reliable.
- **Parsing the webhook body before verifying the signature.** A global JSON body parser registered earlier consumes the stream; mount the raw-body route first, scoped to its real path.
- **Wrong signing secret** (test secret in live, or another endpoint's secret) looks like a signature bug.
- **Regenerating the idempotency key per attempt**, or reusing one for a different amount.
- **Floats and mixed units.** Use integer minor units and the currency's exponent; zero-decimal currencies exist.
- **Trusting a client-sent amount or price.** Compute the amount server-side from your catalog.
- **Treating the first retry schedule as policy.** Provider retry behavior is configurable; your access and grace rules are product decisions to record explicitly.
- **Logging full payloads.** Payment objects carry personal data; log IDs and statuses.
- **Skipping reconciliation.** Missed events are normal; a nightly comparison catches them.

## Requirements

- A payment provider account with test-mode credentials (inherent to the integration; the skill itself needs nothing paid). Live credentials only through the approval gates.

## References

- [references/order-and-idempotency.md](references/order-and-idempotency.md): order and payment tables, idempotency flow, state machine.
- [references/events-and-lifecycle.md](references/events-and-lifecycle.md): event-to-action table for payments, subscriptions, trials, dunning, refunds and disputes.
- [references/security-and-test-matrix.md](references/security-and-test-matrix.md): PCI scope notes, security checklist, test-to-live checklist, test scenarios.
