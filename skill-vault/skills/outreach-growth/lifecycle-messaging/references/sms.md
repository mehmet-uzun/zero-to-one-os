# SMS as a layer on top of email

SMS earns the right to interrupt only because the recipient opted in. Use it for messages that lose value if they wait 24 hours; everything else stays on email.

> Operational guidance, not legal advice. For large programs or several countries, have the consent setup reviewed by a lawyer who knows the regions you send to.

## Contents
- SMS or email
- Compliance first (checklist)
- Segment math and copy rules
- Flow templates
- WhatsApp
- Frequency, suppression and sunset rules
- Metrics
- What the sending platform must handle

## SMS or email

| Use case | Channel | Why |
|---|---|---|
| Abandoned cart recovery | SMS first, email backup | Read within minutes; email may wait a day |
| Order, shipping, delivery updates | SMS | Wanted now, on the phone |
| Flash sale, limited drop | SMS | Urgency is the point |
| Auth codes, security alerts | SMS (or app push) | Must arrive in seconds |
| Appointment, renewal or payment reminders | SMS + email | Short nudge by SMS, details by email |
| Welcome series | Email primary, one SMS confirmation | Long-form content belongs in email |
| Educational nurture, newsletter | Email only | Too much text, cost adds up |
| Win-back | Both | SMS for the nudge, email for the offer detail |
| Post-purchase upsell | SMS | Rides the purchase moment |

## Compliance first (checklist)

Run this before designing any SMS flow and flag blockers at the top of the plan.

- [ ] **Consent per subscriber, recorded.** Express, affirmative opt-in for marketing SMS (no pre-checked boxes, not bundled with terms of service). Keep timestamp, source page or keyword, IP if available and the exact disclosure text shown. Transactional messages (order, delivery, account alerts) for a transaction the user started are a separate, lighter bucket; marketing content inside a transactional message needs marketing consent.
- [ ] **Disclosure next to the phone field**: program name, expected frequency, "message and data rates may apply", STOP and HELP instructions, links to terms and privacy policy, and that consent is not a condition of purchase.
- [ ] **STOP handling within seconds** for every variant: STOP, STOPALL, END, CANCEL, UNSUBSCRIBE, QUIT, OPTOUT (plus local-language equivalents you accept). One confirmation reply is allowed, then nothing. Never require a login to opt out.
- [ ] **HELP handling**: reply with brand name, support contact and STOP instructions. HELP replies are not marketing.
- [ ] **Quiet hours in the recipient's local time**: default window 09:00-20:00. Some regions are stricter than national law; area codes and country codes do not always reveal where the person is, so when unsure use the narrowest window that fits all likely zones.
- [ ] **Sender identity in every message**: "Acme: ..." at the start, even in automated flows. Recipients do not see a "from" name the way email shows one.
- [ ] **Opt-out line**: required on the opt-in confirmation; include it on promotional messages (carriers expect it, some regions require it on every message).
- [ ] **Regional consent and registration requirements checked for every country you send to.** Some require registering the brand, use case and sample messages for the sending number before traffic is delivered (unregistered traffic is filtered or throttled, and the sample text must match what you actually send); some require explicit opt-in and easy withdrawal with data-subject rights; some require sender identification plus a mailing address and contact method in every message. When a program spans regions, apply the strictest rule to everyone and store the consent jurisdiction per subscriber.
- [ ] **Records retained** for the required period (consent, opt-out, message log) and a process for access and deletion requests.
- [ ] **Quarterly test**: send STOP and HELP from a real phone and confirm both still work.

## Segment math and copy rules

| Encoding | Single message | Per part when concatenated | Triggered by |
|---|---|---|---|
| GSM-7 | 160 characters | 153 | Basic Latin letters, digits, common punctuation, some accented letters (for example é, ñ, ö, ü) |
| UCS-2 | 70 characters | 67 | Any character outside GSM-7: most emoji, curly quotes, many accented or non-Latin letters (for example ş, ğ, ı) |

- GSM-7 extension characters (`^ { } [ ] ~ | \` and the euro sign) count as two characters.
- One non-GSM character switches the whole message to UCS-2. Replace curly quotes with straight ones and drop decorative emoji unless the test shows they pay for the extra segments.
- Each segment is billed. A 161-character GSM-7 message is two segments; MMS (image plus up to about 1,600 characters) costs several times an SMS.

Copy structure, in this order:
1. Sender ID ("Acme:")
2. Hook: the first five words decide whether the rest is read
3. Value: what is in it for them, specifically
4. One CTA with one short link (branded short domain if possible; UTM-tag it: `utm_source=sms&utm_medium=sms&utm_campaign=<name>`)
5. Opt-out line where required ("Reply STOP to opt out")

Voice: conversational, no subject line, no formatting, no ALL CAPS except codes. A first-name token helps when the data is clean; fake intimacy ("Hey friend!") backfires.

Report every SMS draft with its character count, encoding and segment count.

## Flow templates

Tokens: `[FirstName]`, `[short.link]`. Counts assume GSM-7.

**Welcome / opt-in confirmation**
- Send 1, immediately: `Acme: Welcome! Your 10% code: WELCOME10. Shop: [short.link] Reply STOP to opt out, HELP for help. Msg & data rates may apply.` (125 chars with the placeholder, about 130 with a real short link: 1 segment; the footer is required on this first message)
- Send 2, +24 h, optional: reminder of the code and top picks
- Send 3, +7 days, only if no purchase: last-chance reminder

**Abandoned cart** (stop on purchase, opt-out or 48 h)
- +30 min: `Acme: [FirstName], your cart is still here: [short.link]`
- +4 h if no purchase: soft urgency and social proof
- +24 h if no purchase and margin allows: discount. Never discount in the first message; exclude repeat abandoners and very small carts.

**Browse abandonment**: +1 h after a meaningful browse (3+ product views or 2+ minutes on a product page), one message; skip if they bought something else.

**Post-purchase**
- Immediately: order confirmation and tracking (transactional consent)
- Shipped, delivered: status with tracking link
- Delivery +2 days: how is it going, review prompt (marketing consent)
- Delivery +14 days: cross-sell (marketing consent)

**Win-back** (lapsed customers)
- 60-90 days after last purchase: curated picks
- +14 days if no purchase: offer with expiry
- +14 days, final: last chance and an explicit "reply STOP if you would rather we stop"
- No engagement after the final send: suppress for at least 90 days; after two full cycles with no engagement, remove from the active list.

**Re-engagement** (subscribers silent for 60+ days)
- Send 1: what is new
- Send 2 if no engagement: `Acme: Want to keep hearing from us? Reply YES to stay, or STOP to opt out.`
- No reply: suppress for 60 days, then remove from the active list.

**Replenishment** (consumables): at the expected reorder point (for example day 28 of a 30-day supply), then +7 days with an incentive if no reorder.

**Transactional and account**: order confirmation, shipping, delivery, verification codes ("Acme code: 123456. Expires in 10 min. Do not share."), new-device sign-in alerts. Keep these free of promotional content.

## WhatsApp

For audiences mostly outside the US (Latin America, Europe, Middle East, India, Southeast Asia, Turkey) WhatsApp often replaces SMS for the same flows. It follows different rules; the opt-in, STOP and frequency rules above still apply.

| Topic | Rule |
|---|---|
| 24-hour window | Free-form messages only within 24 hours of the customer's last message. Outside it, send a Meta-approved template |
| Template categories | marketing (cart reminders, offers, anything promotional), utility (order, delivery, account updates), authentication (codes) |
| Pricing | Per delivered template message since July 2025. Marketing templates are always charged; utility and authentication templates are charged outside an open window; service replies and utility templates inside an open window are free (verified on Meta's pricing page; rates differ by country and change, so check the current rate card before budgeting) |
| Quality and limits | Blocks and reports lower the quality rating and can reduce how many people you may message per day; start with the most engaged segment |
| US numbers | Marketing templates to US numbers have been restricted by Meta; keep SMS for US marketing and re-check the current policy before planning |

An early source claimed that service and in-window utility messages become charged from October 2026. The official pricing page did not confirm it at writing time: re-check before relying on either statement.

## Frequency, suppression and sunset rules

- Opted-out numbers are suppressed from everything, immediately.
- Contacts in an active flow are excluded from promotional sends (no double tap). Do not send the same message by SMS and email on the same day.
- Frequency cap: 4-6 marketing texts per week per subscriber at most, fewer for new subscribers.
- Cool-off: after a discount-driven purchase, no promotional SMS for 14 days.
- Throttle bulk sends; burst sending triggers carrier filtering.
- Every send respects the 09:00-20:00 recipient-local window.

## Metrics

| Metric | Healthy range (direct-to-consumer, directional) |
|---|---|
| Opt-in rate (from email subscribers) | 5-25% |
| Click-through rate | 8-15% |
| Conversion per promotional send | 1-5% |
| Opt-out rate per send | under 2%, under 0.5% for promotional |
| List growth per month | 5-15% early, 1-3% steady state |

Track revenue or activation per send, cost per send and the long-term value of SMS subscribers against email-only ones. Test send time, length (SMS vs MMS), discount timing, personalization and CTA wording.

## What the sending platform must handle

Whatever platform you choose, confirm it provides or lets you build:

- [ ] Sender and use-case registration where your regions require it, with sample messages that match real sends
- [ ] STOP and HELP keyword handling for every variant
- [ ] Quiet hours by recipient time zone
- [ ] Suppression list management, synced with email unsubscribes
- [ ] Consent record retention with timestamps and disclosure text
- [ ] Throughput that fits your list size and send frequency, with throttling
- [ ] Delivery reporting that distinguishes filtered from delivered

Raw API providers leave STOP handling, quiet hours and consent records to you; full marketing platforms usually include them. Prefer the cheapest option that covers this checklist.
