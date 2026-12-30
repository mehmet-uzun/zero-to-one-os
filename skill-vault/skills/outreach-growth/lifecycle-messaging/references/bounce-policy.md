# Bounce, complaint and subscription-state policy

Concepts only; no sending platform is assumed. Apply the same rules in whatever tool you use.

## Contents
- Subscription states
- Bounce types and default policy
- Wiring bounce sources into one suppression list
- End-to-end test
- Open and click tracking

## Subscription states

| State | Meaning | Gets promotional lifecycle sends? |
|---|---|---|
| unconfirmed | Added without their own confirmation (import, API, single opt-in form) | Only on single opt-in lists with a recorded permission source |
| confirmed | Clicked the confirmation link (double opt-in) | Yes |
| unsubscribed | Withdrew consent | Never; also suppress for sales outreach |

On a double opt-in list send only to `confirmed`. Keep the confirmation timestamp and source with the record.

## Bounce types and default policy

| Type | Cause | Count before action | Action |
|---|---|---|---|
| Soft | Mailbox full, out-of-office, temporary server error (4.x.x) | 2 | None at first; after the count, pause the address for the flow and retry later; remove after repeated soft bounces over several sends |
| Hard | Address does not exist, domain invalid (5.x.x, "mailbox not found") | 1 | Add to the shared suppression list at once |
| Complaint | Recipient marked the mail as spam (feedback loop) | 1 | Add to the shared suppression list at once; review which flow and email triggered it |

- A bounce that cannot be classified is treated as soft, never as hard.
- Counters are per address across all flows, not per campaign.
- Complaint rate above 0.1% or bounce rate above 2% on a flow: pause the flow and clean the list before sending more (thresholds: the cold-outreach deliverability guide).

## Wiring bounce sources into one suppression list

1. Prefer the sending provider's event webhooks (bounce, complaint) over reading a mailbox; mailbox scanning is the fallback (set a dedicated bounce address as the envelope sender).
2. Authenticate the webhook endpoint with a shared secret; never accept anonymous bounce posts.
3. Record: address, type, source, campaign or flow id, timestamp. Treat the address as the key.
4. Write hard bounces, complaints and unsubscribes to the single suppression list that sales outreach also reads.
5. Run the unsuppress path only through an explicit, logged action by the user.

## End-to-end test

Before launch, prove the chain with the provider's simulator addresses (most providers publish one each for a soft bounce, a hard bounce and a complaint):

1. Add the three simulator addresses as subscribers on a test list.
2. Send a preview or test campaign to each.
3. Confirm after the configured counts: the soft address is still active until its count, the hard and complaint addresses are on the suppression list, and each event carries its flow id.
4. Repeat after any provider, domain or webhook change.

## Open and click tracking

Tracking pixels and rewritten links carry privacy implications under GDPR and KVKK. Prefer aggregate or anonymous tracking (events not tied to a named subscriber) where consent for individual tracking is not recorded; do not judge flow success on opens alone, since privacy proxies inflate them.
