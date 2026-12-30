# Payment events and lifecycle

Event names differ per provider; map your provider's names to these roles from its current documentation. All handlers run after signature verification and deduplication (`external-api-integration`), and re-read the object from the API when ordering matters.

## Contents

- Event to action table
- Subscriptions and trials
- Dunning and retries
- Refunds
- Disputes
- Reconciliation

## Event to action table

| Event role | Action |
|---|---|
| Checkout completed | If the payment status is paid: fulfill. If pending (delayed method): mark `processing`, wait for the next event |
| Delayed payment succeeded | Fulfill (same idempotent step as above) |
| Delayed payment failed or expired | Mark `failed`, release reserved stock, notify the customer |
| Payment succeeded | Mark `paid`, record ledger entry, fulfill once |
| Payment requires action | Keep `requires_action`; the client completes authentication; no fulfillment |
| Payment failed | Mark `failed` with the decline category; keep the order retryable |
| Invoice paid | Extend the subscription period, record revenue |
| Invoice payment failed | Start dunning (below); do not cancel access immediately |
| Subscription created, updated, deleted | Sync plan, status, current period end, cancel-at-period-end flag |
| Trial will end | Notify the customer; confirm a payment method exists |
| Refund created, updated, failed | Update the `refunds` row; on failure alert a human |
| Dispute created | Freeze fulfillment, open an evidence task with the deadline |
| Dispute closed | Record won or lost; adjust the ledger |
| Payment method updated, detached | Update the stored display data; for the default method, prompt for a new one |
| Account deauthorized (platform setups) | Stop acting for that account, clean up its data |

## Subscriptions and trials

- Attach the payment method with a setup intent in an authenticated session so authentication happens up front; later off-session renewals then run without customer interaction where the issuer allows it.
- Trial: create the subscription with a trial end; collect the method at signup or before the trial ends (a product choice, record it). Handle "trial will end" and the first invoice as separate events.
- Plan changes: decide proration behavior explicitly (prorate now, at period end, or none) and test the invoice amounts; never leave the default implicit.
- Entitlements follow the subscription status your handler stored, not the checkout redirect. Treat `past_due`, `unpaid`, `canceled` and `incomplete` as distinct states with explicit access rules.
- Metered billing: send usage with a per-event idempotency key fixed when the usage is recorded; a 2xx on ingestion means accepted, not billed.

## Dunning and retries

- Providers retry failed renewals on a configurable schedule; read the schedule and the end-of-retries action (cancel, mark unpaid, leave past due) from the current docs and set them deliberately.
- Your policy has three parts: grace period (access kept), reminder emails (day offsets), final action. Write them in the code or config as named values.
- A new payment method or a successful retry returns the subscription to active; the handler for "invoice paid" must restore access.
- Do not build a second retry loop that charges the customer on top of the provider's; one owner per retry.

## Refunds

- Create the `refunds` row and key first, then call the provider; the provider call is idempotent with that key.
- Partial refunds accumulate; keep the remaining refundable amount derivable from the table.
- Refunds can fail later (closed account, expired method); handle the failure event and alert.
- Refund and revocation are separate steps: decide whether a refund also revokes access or fulfillment, and implement that explicitly.

## Disputes

- On creation: freeze fulfillment for that order, notify a human, record the evidence deadline.
- Evidence typically covers proof of delivery or use, customer communication, policy acceptance and receipts; collect from your own records.
- A dispute can be filed on an already refunded payment; check refund state before responding.
- Keep a dispute rate metric; providers act on sustained high rates.

## Reconciliation

Nightly job: list provider charges, refunds and payouts for the window and compare with `orders` and `refunds` by `provider_ref` and amount. Report orphans in both directions, amount mismatches and status drift; fix by re-reading the provider object through the same transition function, never by editing rows by hand.
