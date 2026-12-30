# Cancel flows and payment recovery

Churn is voluntary (customer cancels, roughly 50-70% of churn) or involuntary (failed payment, 30-50% and the easiest to fix). Three modes: build a cancel flow, optimize an existing one, set up dunning. Quantify first with `python3 scripts/churn_impact.py inputs.json` (`--example` prints the input shape).

## Cancel flow structure
Trigger, exit survey, dynamic save offer, confirmation, post-cancel. The cancel path must stay visible and complete at every step; many jurisdictions require cancellation to be as easy as signup, and save offers are allowed only if "continue cancelling" is clear. Never hide the button; process the cancellation even if the save flow errors; confirm by email.

Exit survey: one question, single select, 5-8 reasons, optional free text, most common first, "help us improve" framing. The answer must be collected before the offer.

| Reason | Primary offer | Fallback | Do not use |
|---|---|---|---|
| Too expensive | 20-30% off for 2-3 months | Downgrade | Pause |
| Not using enough | Pause 1-3 months | Free onboarding session | Discount |
| Missing a feature | Roadmap preview or workaround | Feature unlock if on a higher plan | Discount |
| Switching to a competitor | Comparison plus match, feedback call | Credit | Generic discount |
| Technical issues | Escalate to support now | Credit and priority fix | Discount |
| Temporary or seasonal | Pause | Temporary downgrade | |
| Too complicated | Onboarding help and human support | | |
| Business closed, or just testing | No offer, let go gracefully | | |

Rules: each reason maps to exactly one primary offer; one primary plus one fallback, not a menu; show currency savings, not only a percentage; time-limit only genuine deadlines; no countdown theatre.

Offer details: discount 20-30% for 2-3 months (never 50%+, it trains cancel-for-a-deal; maximum 2 discounts per session, escalate 15% then 25%). Pause 1-3 months, default 1, data kept and access removed, auto-reactivate with a 7-day advance email, one pause per 12 months, 60-80% of pausers return. Downgrade framed as right-sizing, showing exactly what is kept and lost, data preserved, no upsell prompts for 30 days. Feature unlock or trial extension for low-value-realized users. Personal outreach for the top 10-20% of accounts by MRR.

## Segmentation
- By business type: self-serve is fully automated (2-3 screens, 20-30% save rate); team plans route by MRR (under 100 per month automated; 100-500 automated plus CS follow-up; 500-2,000 CS before cancel completes; above 2,000 require a CS call, still without blocking a legal cancellation path), show team impact, require owner role (30-45% save rate); freemium leads with "switch to free".
- By interval: monthly leads with discount or pause or annual switch; annual leads with pause of the remaining term, plan adjustment, personal outreach, partial refund plus downgrade over full refund plus cancel.
- By state: new (under 30 days) means they have not activated, so offer onboarding not discounts; engaged but price-sensitive has high save potential; dormant (30+ days no login) gets pause and a "what changed" question; power user switching gets a competitive match and feedback call; repeat canceller who took a discount gets no repeat offer.

## Post-cancel
Confirmation with access end date, data retention and reactivation link. Day 7 satisfaction survey, day 30 what's-new, day 60 address their stated reason if resolved, day 90 final win-back. Track saved customers' later lifetime value: a "save" who leaves 30 days later was not a save.

## Proactive retention
Risk signals: login frequency down 50%+, key feature use stops, support spike then silence, billing-page visits, seats removed, data export started (critical), NPS under 6. Health score = weighted mix (login 0.30, feature use 0.25, support sentiment 0.15, billing health 0.15, engagement 0.15); 80-100 healthy, 60-79 check in, 40-59 intervention, under 40 personal outreach. Triggers: usage down 50% for two weeks, no login 14 days, detractor follow-up in 24 h, ticket unresolved 48 h, renewal in 30 days value recap.

## Dunning (involuntary churn)
Stack: pre-dunning, smart retry, dunning emails, grace period, hard cancel.
- Pre-dunning: card-expiry emails at 30, 15, 7 days plus in-app banner at 3 days; backup payment method (best asked right after a recovered failure); card updater services (cut hard declines 30-50%); pre-billing notice 3-7 days before annual charges.
- Decline types: soft (insufficient funds, processing error, generic decline) retry 3-5 times over 7-10 days; hard (expired, stolen, closed) do not retry, ask for a new card; authentication required, send the customer to authenticate; ambiguous "do not honor" retry once then ask for a card.
- Retry schedule without provider smart retries: day 1, 3, 5, 7, 10, aligned to the original success day of month and after paydays, mornings, avoiding weekends.
- Emails (plain text often beats designed): day 0 friendly alert; day 3 reminder; day 7 clear consequences with date; day 10 final warning. Direct payment-update link (no login if possible), what they lose, no blame, support contact, data is kept.
- Grace period 7-14 days; B2B full access, B2C read-only; never immediate lockout for paying accounts; pause, do not delete; win-back at day 30 and 60 after pause, deletion warning at 90.
- In-app: banner on every page load during dunning (dismissible, returns next session, one-click to payment update); final-warning modal. Do not block the product.
- Billing webhooks to handle: payment failed starts dunning, paid stops it and restores access, subscription updated, subscription deleted.

Benchmarks: soft decline recovery 70%+ good, hard 40%+; overall recovery 60%+ good (under 30% poor); pre-dunning prevention 20-30%; dunning recovery 50-60% average. Cancel save rate 25-35% (under 5% means offers do not match reasons); exit survey completion over 80% (under 70% means too long or optional); win-back 5-10% of cancels within 90 days.

## Metrics
Monthly churn under 5% B2C and 2% B2B; net revenue churn negative; offer acceptance 15-25%; pause reactivation 60-80%. Cohort churn by channel, plan, tenure, reason, offer type.

## Cancel-flow experiments (one variable at a time)
Discount 20% vs 30%; pause 1 vs 3 months; survey before vs after the offer; modal vs full page; empathetic vs direct tone. Run through experiment-program; metric is save rate and lifetime value of the saved, not accepted offers alone.

## Implementation checklist
Week 1: survey with 5-7 reasons, one offer per reason, track reasons and save rate, card-expiry emails. Weeks 2-4: fallback offers, pause option, 4-email dunning, smart retries, MRR routing. Month 2+: health score and triggers, offer tests, segmented flows, win-back, cohort analysis. Compliance: US click-to-cancel rules, EU data-retention notice, data export before deletion, deletion honored within 30 days, no marketing from post-cancel data without consent.
