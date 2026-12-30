---
name: lifecycle-messaging
description: "Design automated email, SMS and WhatsApp flows for an opted-in audience: welcome, onboarding, nurture, re-engagement, billing, win-back, lead magnet and opt-in offer. Lifecycle e-posta, drip, nurture dizisi, hoş geldin akışı, SMS ve WhatsApp akışı. Soğuk outreach için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Lifecycle messaging

Design and write automated email sequences for people who opted in (subscribers, trial users, customers), with a defined trigger, goal and exit condition for every flow, an SMS layer only where immediacy earns the interruption, and a lead magnet or opt-in offer as the entry point when the list itself needs to grow.

Paths in this file are relative to the folder that contains this SKILL.md.

## When to use

- A welcome, onboarding, lead nurture, launch, re-engagement, post-purchase or event-based sequence
- Billing emails (renewal reminder, switch to annual, failed payment notices), usage summaries, milestone emails, NPS, review or referral asks
- Win-back for expired trials or cancelled customers
- Auditing an existing lifecycle program for missing flows
- Adding SMS or WhatsApp on top of email (cart recovery, shipping, flash offers, reminders)
- Planning a lead magnet or opt-in offer that feeds a nurture sequence

## When not to use

- Unsolicited first-touch email to prospects who never opted in: use the cold-outreach method. The dividing line is permission: no opt-in, no lifecycle flow.
- Replies to an outbound sequence: use the outreach-reply-triage recipe
- Cancel-flow pages, save offers, payment-retry logic, signup forms and popups: use the conversion-optimization method (this skill writes the dunning and cancellation email copy only)
- In-app onboarding UI and microcopy: use conversion-optimization or ux-microcopy-plain-language
- Landing page or pricing page copy that the emails link to: use conversion-copywriting
- Customer health scoring and churn risk tiers: use the customer-success method

## Requirements

- None. An email or SMS platform is only needed to implement the flows; the output is platform-neutral.
- Optional: a product marketing context file (for example `.agents/product-marketing.md` or `.claude/product-marketing.md`). Read it first and only ask for what it does not cover.
- If the outreach-send-guard hook is installed, any test send through an MCP mail or SMS tool goes through its suppression check and confirmation prompt. Do not try to route around it.

## Steps

1. **Confirm permission before anything else.** Ask how each audience segment entered the list (signup, purchase, trial, form with consent checkbox, imported list). If any segment has no opt-in record, stop treating it as lifecycle and say so. For SMS, require an express consent record (timestamp, source page, disclosure text shown) per subscriber; see [references/sms.md](references/sms.md).

2. **Gather context.** Ask once, then infer reasonable defaults:
   1. Sequence type and the event that triggers entry
   2. Who the audience is and their current relationship with you (subscriber, trial, paid, lapsed)
   3. What they already know or believe about the product
   4. Primary conversion goal and what defines success
   5. Other emails or texts they already receive (to avoid double-tapping)
   6. Current performance (open, click, unsubscribe, conversion) if the flow exists

3. **Map the program before writing.** For a program audit, walk the checklist in [references/email-types.md](references/email-types.md) and mark each flow as present, missing or broken. Rank missing flows by expected impact: activation and failed-payment recovery usually come first, newsletters last. If the list itself is too small, plan the opt-in offer first with [references/lead-magnet.md](references/lead-magnet.md).

4. **Specify each flow.** Every flow needs all six fields; a flow without an exit condition keeps emailing people who already converted.

   | Field | Example |
   |---|---|
   | Trigger | Signed up for trial, no project created after 48 h |
   | Goal | First project created |
   | Length | 3 emails |
   | Timing | +48 h, +4 days, +7 days |
   | Exit conditions | Goal reached, unsubscribed, upgraded, entered a higher-priority flow |
   | Priority and caps | Pauses promotional sends while active; max one lifecycle email per day |

   Default lengths and spacing:

   | Flow | Emails | Spacing |
   |---|---|---|
   | Welcome | 3-7 over 12-14 days | first immediately, then 1-2 days apart |
   | Lead nurture | 5-10 (typically 6-8 over 2-3 weeks) | 2-4 days apart |
   | Onboarding (product users) | 5-7 over 14 days | day 0, 1, 2-3, 4-5, 7, 10-12, 14+ |
   | Re-engagement | 3-5 over about 2 weeks | trigger at 30-60 days inactive |
   | Launch with a real date | 3-7, tied to opening and closing | see template |
   | Failed payment | 3-4 over 7-14 days | day 0, 3, 7, 10-14 |
   | Expired trial win-back | 3-4 over 30 days | day 1, 7, 14, 30 after expiry |
   | Cancelled customer win-back | 2-3 over 90 days | day 30, 60, 90 |
   | Long-term nurture | ongoing | weekly or every two weeks |

   B2B: avoid weekends. B2C: test weekends. Always send in the recipient's local time zone. Prefer behavior triggers (feature used, limit hit, inactivity) over pure time delays. Full templates per flow: [references/sequence-templates.md](references/sequence-templates.md).

5. **Write each email.** One email, one job, one primary CTA.
   - Structure: hook, context (why this matters to them), value, CTA, human sign-off
   - Subject line: clear over clever, specific over vague, 40-60 characters
   - Preview text: 90-140 characters, completes or extends the subject, never repeats it
   - Length: 50-125 words transactional, 150-300 educational, 300-500 story-driven
   - Value before ask: early emails teach or help; the direct offer comes after trust is earned
   - Personalization: merge fields with fallbacks (first name falls back to a neutral greeting); dynamic blocks by segment, stage or behavior
   - Every marketing email carries a working unsubscribe link and the sender's postal address
   On a double opt-in list send only to confirmed subscribers.
   Copy rules, segmentation and testing: [references/copy-guidelines.md](references/copy-guidelines.md).

6. **Add the SMS layer only where it wins.** Use SMS for messages that lose value if they wait 24 hours: cart recovery, order and delivery updates, time-boxed offers, appointment or renewal reminders, auth codes. Keep education and newsletters on email. For each SMS: sender ID at the start ("Acme: ..."), one CTA, one short link, opt-out line on the first message and on promotional sends, character and segment count (160 GSM-7 or 70 UCS-2 per single segment), and a send time inside 09:00-20:00 recipient-local. Do not send the same message by SMS and email on the same day. Details and templates: [references/sms.md](references/sms.md).

7. **Plan bounce handling and measurement.** Set per-type bounce and complaint actions (hard and complaint: suppress after 1; soft: after 2; unclassified counts as soft), route provider webhooks into the one suppression list and prove it with simulator addresses: [references/bounce-policy.md](references/bounce-policy.md). Then name the primary metric per flow before launch (activation rate, recovery rate, conversion to paid, reactivation rate). Track open (benchmark 20-40%), click (2-5%), unsubscribe (keep under 0.5% per send) and the flow goal. Test one variable at a time, subject line first, with a sample size large enough to call a winner.

8. **Deliver** in the output format below. For more than one flow, start with a one-line program map (flow, trigger, goal, status).

## Output format

```
Sequence: [name]
Trigger: [event that starts it]
Goal: [primary conversion]
Audience and permission: [segment, how they opted in]
Length / timing: [N emails, spacing]
Exit conditions: [goal reached, unsubscribed, moved to flow X]
Priority and caps: [what it pauses, frequency limit]

Email [#]: [purpose]
Send: [delay or condition]
Subject: [40-60 chars]
Preview: [90-140 chars]
Body: [full copy]
CTA: [button text] -> [destination]
Segment / conditions: [if any]

SMS [#] (if used): [copy] ([chars] chars, [segments] segment, GSM-7|UCS-2), send window, stop conditions

Metrics: [primary metric, guardrails, first A/B test]
```

## Verification

Before delivering, confirm and state:

- [ ] Every segment in the flow has an opt-in source; nothing cold slipped in
- [ ] Every flow has trigger, goal, length, timing, exit conditions and priority rules
- [ ] Every email has exactly one primary CTA and a subject inside 40-60 characters (count them)
- [ ] Preview text does not repeat the subject
- [ ] Unsubscribe link and postal address are in every marketing email
- [ ] Every SMS has a sender ID, one link, a character and segment count, an opt-out line where required, and a send window inside 09:00-20:00 recipient-local
- [ ] No recipient gets the same message by email and SMS on the same day; active-flow members are excluded from promotional blasts
- [ ] Each flow names its primary metric and a first test
- [ ] Bounce, complaint and unsubscribe events reach one suppression list (tested with simulator addresses)

## Pitfalls

- **Treating an imported or purchased list as opted-in.** It is cold outreach with different rules; route it to cold-outreach or drop it.
- **No exit condition.** Upgraded customers keep receiving "upgrade now" emails and unsubscribe.
- **Time-only triggers.** "Day 3" means nothing if the user already did the thing; trigger on behavior where the data exists.
- **Several asks per email.** Watch, read, book and reply in one email; none of it happens.
- **Discount in the first recovery message.** It trains people to abandon carts or trials; hold incentives for the second or third touch.
- **Empty usage reports.** A summary with zero activity is worse than none; suppress it or switch to a help email.
- **Ask-for-review after a billing problem or bug.** Time review requests after a success, a resolved ticket or a renewal.
- **SMS as a second newsletter.** Daily promotional texts spike opt-outs; cap at 4-6 marketing texts per week per subscriber, lower for new ones.
- **Emoji or curly quotes in SMS.** They switch the message to UCS-2 and halve the characters per segment.
- **Ignoring the unsubscribe signal across channels.** An unsubscribe from lifecycle email also belongs on the suppression list used for any sales outreach.

## References

- [references/sequence-templates.md](references/sequence-templates.md): welcome, lead nurture, re-engagement, onboarding and launch templates, email by email
- [references/email-types.md](references/email-types.md): lifecycle email catalog (onboarding, retention, billing, usage, win-back, campaigns) and the program audit checklist
- [references/copy-guidelines.md](references/copy-guidelines.md): structure, length, CTA, personalization, segmentation, testing and metrics
- [references/bounce-policy.md](references/bounce-policy.md): subscription states, bounce and complaint thresholds and actions, webhook wiring, simulator test, tracking privacy
- [references/sms.md](references/sms.md): SMS and WhatsApp versus email, compliance checklist, segment math, SMS flow templates and frequency rules
- [references/lead-magnet.md](references/lead-magnet.md): format by buyer stage, gating strategy, form fields, delivery and thank-you page, benchmarks
- [references/lead-magnet-writing.md](references/lead-magnet-writing.md): writing the content itself: outline, sections, worksheet, scorecard bands, opt-in and thank-you copy
