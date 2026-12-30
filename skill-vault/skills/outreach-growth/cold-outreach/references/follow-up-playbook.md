# Follow-up playbook

A large share of cold replies come from follow-ups, not the first email, yet most follow-ups are useless. The only follow-up worth sending adds something new: a new angle, a new proof point, a new question or a new frame. They did not miss your email; they read it and felt no reason to answer.

## Rules

- Each touch stands alone: assume they never read the earlier ones. Do not recap or quote previous emails.
- One new value point per email. This naturally forces a different angle each time.
- Gaps increase over time. Persistent, not desperate.
- Later touches get shorter. The breakup is 3-5 sentences.
- Never two heavy asks back to back. Trigger, social proof, value, direct question, referral, breakup works; ask, ask, ask, ask does not.
- Reply rates fall and spam complaints rise sharply after the fourth follow-up. Cap a silent contact at 5 emails on one channel (6 only for high-value named accounts).
- If you have nothing new to add, do not send.
- If the prospect replies at any point, stop the sequence and handle the reply (see the reply triage recipe).

## Choosing the sequence

The sequence is a per-job parameter. Under the default evidence-first profile ([evidence-first-playbook.md](evidence-first-playbook.md)) the short sequence uses business days: initial, follow-up after 5 business days, final at the earliest 5 business days after that; the angle comes from the company card's verified new detail, and the touch limit and company gap are enforced by the send guard when the campaign is configured. The longer rows below are for the `volume` profile or a job whose nature justifies them (a fresh dated trigger, hot intent, a named high-value account); write the reason in the campaign profile.

| Sequence | Touches | Span and cadence | Use when |
|---|---|---|---|
| Short (volume default; evidence-first uses business days, see above) | 3 | Day 0, day 4-5, day 10-12 | No strong reason to go longer; investor outreach; small, high-value lists |
| Trigger-based | 3-5 | 1-3 weeks, front-loaded while the trigger is fresh | A dated trigger under 30 days old is the hook |
| Fast-track | 4-5 | About 2 weeks: day 0, 2-3, 5-6, 9-10, 14 | Hot intent: active evaluation, competitor switch, explicit public request |
| Classic | 5-6 | Day 0, 3-4, 8-9, 14-16, 21-25, (30-35 breakup) | Standard segment with a clear signal |
| Re-engagement | 3-5 | 2-4 weeks | Past prospects, stalled or lost deals, old conversations; needs a genuinely new reason |
| Account-based long play | Up to 6 emails within 12-14 touches across channels | 4-6 weeks | Named high-value accounts only, spread across email, professional network and phone |

Intent decides length: hot signals get shorter, faster sequences; a fit-only prospect with no signal gets the short sequence, and if it stays silent, recycle it until a real trigger appears instead of adding touches. Long nurture of people who have not opted in belongs nowhere; once someone opts in, move them to lifecycle messaging.

## Timing

- Send Tuesday to Thursday, 9-11 or 13-15 in the prospect's local time.
- Avoid Monday mornings and Friday afternoons.
- Waiting about 3 days before the first follow-up performs better than next-day follow-ups.

## Angle rotation

| Angle | Description | Example opener |
|---|---|---|
| Trigger event | The specific reason you reached out | "Saw the funding announcement..." |
| Adjacent pain | A related problem they likely also have | "The challenge right after that is usually..." |
| Social proof | A similar customer's result | "A team in your situation..." |
| Industry trend | An external force making the problem urgent | "New data residency rules are tightening..." |
| Data point | A number that reframes the problem | "Average ramp in your segment is 4.2 months..." |
| Counterintuitive insight | What most people in their role get wrong | "Most teams solve this by hiring more, which makes it worse..." |
| Resource | Something useful with no strings | "Put together a one-page checklist on exactly this..." |
| Direct question | Plain, honest ask | "Is this even a priority right now?" |
| Referral ask | Ask for the right person | "Am I talking to the right person here?" |
| Breakup | Close the loop | "I'll stop after this one." |

## Email by email (classic six)

1. **First touch (day 0)**: specific opener, clear link between their situation and what you do, one low-friction ask. Highest personalization effort.
2. **New angle (day 3-4)**: a different pain in the same area, or a relevant customer story. Structure: new observation (1-2 sentences), why it matters to them (1-2), soft question.
   > A lot of teams at your stage hit the same wall: ramp time on new reps stretches from 3 months to 5+ because the playbook that worked at 5 reps doesn't hold at 15. It's an enablement problem that only shows up once you're in it. Is that on your plate now, or later?
3. **Value add (day 8-9)**: give before asking again. Something specific about them (1 sentence), the insight or resource (2-3), "useful?".
4. **Direct question (day 14-16)**: two or three lines, no setup.
   > Is ramp time actually a priority right now, or is the timing off? Either answer helps me know whether to stay in touch.
5. **Referral (day 21-25)**: you may be reaching the wrong person. Name the role you need, ask for a name.
6. **Breakup (day 30-35)**: see below.

Shorter variants: three touches (first touch, value add on day 5, breakup on day 12) for volume prospecting; four touches (first, new angle day 4, direct question day 10, breakup day 20) as a balanced default when the short sequence is not enough.

## The breakup

Signals the last email, leaves the door open, offers one final path (reply, referral, later), under 5 sentences. It often draws the highest reply rate of the sequence because people dislike open loops.

```
[This is my last note on this - 1 sentence]
[Happy to pick it up if timing changes - 1 sentence]
[Optional: a name if someone else owns it - 1 sentence]
[Warm close tied to their goal - 1 sentence]
```

> I'll stop cluttering your inbox after this one. If ramp time becomes a priority, reply here and I'll pick it up. If someone else owns onboarding, a name would help. Either way, good luck with the expansion.

**Number reply format** (near-zero effort):

> Since I haven't heard back, I'll keep it simple. Reply with a number: 1, worth a talk; 2, not now, check back in 3 months; 3, not interested, please stop.

Honor the breakup: no further contact on this sequence. A "3" or any stop request goes to the suppression list.

Avoid in the breakup: passive aggression ("I've tried to reach you several times"), fake urgency ("last chance"), asking why they didn't reply, "Should I close your file?" pressure lines.

## Phrases that kill follow-ups

| Phrase | Why |
|---|---|
| "Just checking in" / "Just following up" | Adds nothing, signals you have nothing new |
| "Did you see my last email?" | Guilt trip; they saw it |
| "Bumping this to the top of your inbox" | Presumptuous |
| "I never heard back" | Measurably lowers booked meetings |
| "I wanted to make sure this didn't get lost" | Patronizing |
| "I know you're busy, but..." | Everyone is busy |
| Forwarding the original email again | Lazy; they have it |
| Two emails on the same day | Only for a genuine error correction |

## CTA by seniority

- **Executives, founders**: lowest possible effort. "Curious?", "Worth 2 minutes?", "Wrong person?"
- **Mid-level managers**: more specific value. "Want me to walk through how a similar team saved 15 hours a week?"

Higher in the organization means less friction you can ask for.
