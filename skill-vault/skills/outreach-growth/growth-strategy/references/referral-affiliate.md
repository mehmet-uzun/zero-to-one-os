# Referral, affiliate and viral mechanisms

Goal: a referral system that actually runs: the right mechanics, triggers, incentives and measurement so customers do acquisition for you. Three modes: design a new program, optimize an existing one (diagnose where the loop breaks), launch an affiliate program.

## Context to gather (ask only what is missing)

Program type (customer referral, affiliate, or both; B2B or B2C); average LTV (sets the incentive ceiling); current CAC from other channels; existing program, current referral rate, incentives tried; is the product shareable, does it have network effects, do customers already talk about it; tools and budget for incentives.

## Step 0: should you engineer virality first?

Before building a reward program, place the product on the viral potential spectrum. Do not force virality where it does not fit.

- Natural (build for it): collaboration tools (value grows when you invite others), communication tools (cannot use alone), products with user-facing outputs (every use exposes the product to non-users).
- Limited (do not force it): backend or infrastructure, competitive-advantage tools users hide, internal-only tools. Invest in referral rewards, content and partnerships instead.

### Seven viral mechanisms (most are non-incentive: built in, not paid for)

1. "Powered by" badge on user-facing output (every page, form or widget a customer ships becomes an ad; often free-tier only).
2. Exposure loops: normal use exposes the product to non-users (meeting invites, sent-via signatures). Strongest when using the product confers status.
3. Social sharing: output natively shareable with a branded hook (a hashtag, one-tap share on milestones and artifacts).
4. Embeds: users embed content elsewhere, carrying the brand and a link back.
5. Watermarks or mandatory badges baked into output; free tier carries the mark, paid removes it.
6. Referral programs: the one incentive-driven mechanism; use when the product does not spread naturally.
7. Product-driven word of mouth: earned through the product experience, not bolted on; engineering the other six makes it easier to trigger.

## Referral vs affiliate

| | Customer referral | Affiliate |
|---|---|---|
| Who promotes | existing customers | external promoters: bloggers, creators, complementary products, newsletters, agencies |
| Motivation | loyalty, reward, social currency | commission, audience alignment |
| Best for | consumer, prosumer, small-business, low-ticket, naturally shareable | B2B, high LTV, content-heavy niches, reaching audiences you lack |
| Activation | triggered by aha moment or milestone | recruited and onboarded proactively |
| Payout | account credit, discount, cash | revenue share or flat fee |
| Scale | with the user base | with partner recruitment |
| Trust and volume | higher trust, lower volume | higher volume, variable trust |

Rule of thumb: enthusiastic and social customers, start with referrals; businesses buying for a team, start with affiliates.

## The referral loop

Trigger moment -> share action -> referred user converts -> reward -> loop. If any stage is weak the loop breaks.

1. Trigger moment. High-signal: right after the first aha moment (never at signup, never in a footer), after a milestone ("you saved your 100th hour"), after exceptional support (post-resolution satisfaction score 9-10, then ask), after renewal or upgrade, after a public win (a customer posts about you, follow up with the link). Does not work: day-1 asks, onboarding e-mail asks.
2. Share action. Remove friction. Ranked by effectiveness: in-product sharing, personalized link, e-mail invitation, social share, referral code (works offline). Pre-filled but editable message written in first-person customer voice (marketing-sounding drafts get deleted); one-click send; mobile-friendly; for B2B add team-chat sharing.
3. Referred user converts. Personalized landing ("invited by <name>, here is your bonus"), incentive visible above the fold, attribution from landing through conversion (track across sessions or referral is undercounted), clear CTA, minimal signup friction because referred users are warm. A/B test the referral landing page like paid traffic.
4. Reward delivered. Fast and clear; confirm eligibility when the referred user signs up, notify the referrer immediately, show status in the dashboard ("2 friends joined, you earned 40"). Reward at the aha moment or milestone rather than signup (but delay payout until activation for fraud control).

## Incentive design

- Single-sided (referrer only): simpler, works for high-value products with strong hooks and enthusiastic customers; cheaper per referral.
- Double-sided (both): higher conversion, gives the referrer a generous reason to share. Rule: referral rate under 1%, go double-sided; over 5%, single-sided is usually more profitable.
- Tiered: three levels maximum, each meaningfully better (for example 1 referral = credit, 3 = larger credit plus a feature, 10 = cash plus ambassador status).
- Lead with the bigger-feeling number: under about 100 in price, lead with the absolute amount ("10 off", not "40% off"); over about 100 test the percentage.
- Reduce friction: one-click share, pre-written messages, placement at the trigger moment, not buried in settings.

| Reward type | Best for |
|---|---|
| Account credit | subscription software |
| Discount or free months | commerce, usage-based, subscription (may attract freebie seekers) |
| Cash | high LTV, consumer, marketplaces (can feel transactional) |
| Feature unlock | freemium (cheap, only works for gated features) |
| Status or recognition | community and loyalty |
| Swag or gifts | brand-focused (logistics cost; shareable) |
| Charity donation | mission-driven, enterprise (lower personal motivation) |

Sizing:

- Maximum reward = (LTV x gross margin) - target CAC. Example: LTV 1,200, margin 70%, target CAC 200 gives 640 ceiling.
- Account credit at least 10% of first month's value; cash capped near 30% of first payment.
- Keep total reward (both sides) at or under about 60% of paid CAC for the program to beat paid; run `scripts/referral_roi_calculator.py` to model it.
- Typical ranges: consumer 10-50 or 10-25% of first purchase; B2B software 50-500 or 1-3 months free; enterprise custom.

## Diagnose before you optimize

| Metric | Healthy benchmark | If below |
|---|---|---|
| Program awareness | above 40% of active users know it exists | promote in product, post-activation e-mails |
| Active referrers | 5-15% of active users | improve trigger moments and visibility |
| Share rate | 20-40% of those who see it | simplify the flow, improve message |
| Referred conversion | 15-25% (vs 5-10% organic) | improve landing, strengthen incentive, show the referrer's endorsement |
| Reward redemption | above 70% within 30 days | reduce friction, send reminders |

Referral rate benchmarks (share of customers who refer): good 10-25%, great 25-50%, exceptional 50%+. Referrals per referrer: average 1-2, good 2-5, exceptional 5+. Viral coefficient K = invitations per user x conversion rate (K above 1 is viral; below 1 referrals amplify other acquisition; example: 3 invitations x 15% = 0.45).

| Problem | Fix |
|---|---|
| Low awareness | prominent in-app prompts |
| Low share rate | one-click sharing, success-state prompts |
| Low conversion | optimize referred-user experience |
| Fraud or abuse | verification, limits, delayed payout |
| One-time referrers | tiers or gamification |

Pull one lever at a time and measure before moving to the next. Tests to run: incentive amount, type, single vs double-sided, timing; messaging (program description, CTA, landing copy); placement of the prompt. Typical findings (directional): referred customers show higher LTV (about 16-25%), lower churn (about 18-37%), and refer others at 2-3x the rate.

Metrics to track weekly: referral rate (referrals sent / active users), active referrers %, referral conversion, CAC via referral (reward cost / new customers), referral revenue contribution, K. Program ROI = (revenue from referred customers minus program costs) / program costs, where costs are rewards plus tools plus management time. Track separately: cost per referred customer, LTV of referred customers, payback period.

## Affiliate programs

Commission structures: percentage of first sale or first year (10-30%); flat fee per qualified action (5-500, for lead generation, trials, demos); recurring commission (10-25% of recurring revenue, for example 12 months); tiered (higher rate at higher volume).

Cookie window (credit after click): 24 hours for high-volume low-consideration; 7-14 days standard commerce; 30 days standard software and B2B; 60-90 days long cycles; lifetime for premium relationships. Minimum 30 days for B2B, 90 for long cycles.

Power-law mechanics:

- About 20% of affiliates drive about 80% of results. Identify super-promoters and invest in them (higher rate, custom assets, early access, direct relationship). Activating 10 great affiliates beats recruiting 1,000 passive ones.
- Buyout clause for high performers on recurring commissions: the right to buy out the future stream for a lump sum, commonly around 12x the monthly commission; caps long-term liability and gives the affiliate a clean exit.
- Launch-affiliate tactic: time promotion around a launch or hard deadline with a shared date, shared assets and a reason for audiences to act now (bonus, cohort, closing offer) so promotion stacks instead of trickling.

Recruitment sources: customers who create content, industry bloggers and reviewers, video creators in the niche, newsletter writers, complementary tools, consultants and agencies, and people who link to competitors (backlink analysis). Personalize outreach: reference a specific piece of their work, state the commission and extra benefits (early access, co-marketing); run a 10-affiliate pilot before scaling and start with a list of about 50 targets.

Affiliate kit: unique tracking links or codes, product overview and key benefits, target audience description, competitor comparison, approved images and banners, sample copy and talking points, case studies, demo access, FAQ and objection handling, payment terms and schedule. A program without a kit produces inaccurate promotion or none.

Before launch checklist: commission structure; cookie window; tracking platform (a payment-integrated affiliate platform, a partner platform, or custom); agreement with legal review; payment terms (threshold, frequency, method); affiliate landing page.

## Fraud prevention

Common: self-referrals with fake accounts, referral rings, coupon sites posting codes, fake e-mail addresses, device or location spoofing.

- Technical: e-mail verification, device fingerprinting, IP monitoring, delayed payout until activation, minimum activity threshold.
- Policy: clear terms, maximum referrals per period, clawback on refunds and chargebacks, manual review of suspicious patterns.
- Structural: require a meaningful action from the referred user, cap lifetime rewards, pay in product credit (less attractive to fraudsters).

## Example program patterns (generic)

- Storage-style double-sided: both sides get extra capacity; reward tied directly to product value, low friction, gamified progress.
- Ride-style double-sided credit: immediate clear value, easy code or link, triggered at natural moments.
- Newsletter tiers: swag at 3, 5, 10, 25 referrals; gamification drives ongoing engagement, physical rewards are shareable, low cost relative to subscriber value, builds identity.
- Education-targeted credit: targets a high-sharing audience in a product that spreads in teams; credit keeps users engaged.

## Launch plan and e-mails

Before launch: goals and success metrics; incentive structure; tool or build; referral landing page; tracking and attribution; fraud rules; terms and conditions; end-to-end flow test. Launch: announce to customers, add in-app prompts, update the site, brief support. First 30 days: review the funnel, identify top referrers, gather feedback, fix friction, remind non-referrers.

E-mails: a launch e-mail ("you can now earn <reward> for sharing <product>; they get <their reward> too", unique link, three numbered steps); a nurture sequence (day 7 reminder, day 30 "know anyone who would benefit?", day 60 success story plus prompt, after a milestone "you achieved X, know others who would want this?"), and a reward-notification e-mail sent immediately.

## Proactive flags

Asking at signup; reward under 5% of LTV with a low referral rate (math is broken); no instant reward notification; generic marketing-sounding share message; tracking that stops at first visit; affiliate program without a partner kit.

## Output artifacts

Program spec (loop, incentives, triggers, share mechanics, measurement plan); metric scorecard against benchmarks with the weak link named; ROI comparison of 3-5 reward structures from the calculator; in-app prompts, e-mail and landing copy; affiliate launch checklist and commission recommendation; K-factor model with current and target.

## Verification

Calculator run with real LTV, CAC, rates (inputs labelled measured or assumed); reward at or under the ceiling formula; trigger moment is after aha; fraud rules written; attribution covers multi-session paths.

## Pitfalls

Paying rewards for a product with natural virality before building the loop into the product; one-sided reward when the referral rate is under 1%; rewarding at signup; recruiting a long tail of dormant affiliates; ignoring refunds in reward payout.
