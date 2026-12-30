# Lifecycle email catalog and audit checklist

Use as an implementation reference per email type and, at the end, as the program audit checklist.

## Contents
- Onboarding emails
- Retention emails
- Billing emails
- Usage emails
- Win-back emails
- Campaign emails
- Program audit checklist

## Onboarding emails

| Type | Trigger | Goal | Shape |
|---|---|---|---|
| New users series | Signup (free or trial) | Activation, reach the aha moment | 5-7 emails over 14 days: welcome + next step (0), quick win (1), key feature (3), social proof (5), check-in + help (7), advanced tip (10), upgrade or next milestone (14). Metrics: activation rate, feature adoption |
| New customers series | Converts to paid | Reinforce the decision, drive adoption, reduce early churn | 3-5 emails over 14 days: thank you + what's next (0), setup checklist (2), pro tips for paid features (5), similar customer story (7), check-in + support resources (14). Reinforcement and expansion, not conversion |
| Key step reminder | Critical setup step not done after X time (integration not connected in 48 h, no teammate invited in 3 days, profile incomplete after 24 h) | Complete the high-value action | 1-3 emails: remind what they started, why the step matters, direct link to finish, offer help |
| New user invite | A user invites a teammate (recipient: the invitee) | Activate the invitee | Invite (0), reminder (2), final reminder (5). Use the inviter's name, explain what they join, single accept CTA |

## Retention emails

| Type | Trigger | Approach |
|---|---|---|
| Upgrade to paid | Trial ending (day 10, 12, 14), usage limit hit, premium feature tried, highly active free user | 3-5 emails: value summary, what they are missing, who else upgraded, trial-ending urgency, last chance with easy path |
| Upgrade to higher plan | 80% of seats, 90% of usage limit, higher-tier feature attempted | 1-3 emails: acknowledge growth, show what the next tier unlocks, quantify value against cost, one-click path |
| Ask for review | Milestone (30/60/90 days), measurable result, resolved support ticket, renewal | Single short email: thanks, the specific value or milestone, why reviews help others decide, direct link to the review site or app store. Never after a billing issue or bug |
| Proactive support | Usage drop week over week, repeated failed actions, repeated help-doc views, stuck at one onboarding step | Single email from a person (support or CSM): "I noticed you..." if the data allows, offer direct help, no sales pitch |
| Product usage report | Weekly, monthly or quarterly | Key metrics, change against the previous period, achievements, one suggestion, light CTA. Suppress when activity is empty |
| NPS survey | Quarterly or after a milestone | Only the NPS question first, follow-up "why" form, personal sender, say how feedback is used. Promoters 9-10: thank + review or referral ask. Passives 7-8: what would make it a 10. Detractors 0-6: personal outreach |
| Referral program | Promoter NPS, achieved result, renewal, seasonal campaign | Remind them of their success, explain the offer for both sides, unique share link |

## Billing emails

| Type | Trigger | Approach |
|---|---|---|
| Switch to annual | Monthly renewal date, 3-6 months of loyalty, year end, announced price increase | Exact savings, any extra benefits, lock-in-current-price message, one-click switch |
| Failed payment recovery | Payment fails | Day 0 friendly notice + update link; day 3 reminder, service may be interrupted; day 7 urgent, account will be suspended; day 10-14 final notice, what they lose. Assume an accident (expired card), no guilt, single CTA. Metrics: recovery rate, time to recovery |
| Cancellation survey | Subscription cancelled | Prefer the in-app survey; email only if skipped; personal outreach for high-value accounts. Ask the main reason, what could have been better, whether anything would change their mind, whether you can help with the transition. Targeted save offer by reason (pause, downgrade, training, discount) |
| Upcoming renewal reminder | 14 or 30 days before renewal | Date and amount, what is included, how to update payment or plan, any pricing or feature change, optional upsell. Required for annual and high-value contracts |

## Usage emails

| Type | Trigger | Approach |
|---|---|---|
| Daily, weekly or monthly summary | Time-based | Daily: notifications and quick stats (high-engagement products only). Weekly: activity, highlights, suggestions. Monthly: report, achievements, ROI if calculable. Structure: metrics at a glance, achievements, breakdown, what to try next, CTA |
| Milestone notification | First action done, 10th or 100th item, goal reached, team milestone, streak | Celebration tone, the specific achievement, context (against before or peers), next milestone |

## Win-back emails

| Type | Trigger | Approach |
|---|---|---|
| Expired trial | Trial ended without conversion | 3-4 emails over 30 days: day 1 what you are missing, day 7 what held you back (feedback), day 14 incentive (discount or extended trial), day 30 door is open. Segment by trial engagement: high (remove friction), low (fresh start, more onboarding), none (ask what happened, offer a demo) |
| Cancelled customer | 30, 60, 90 days after cancellation | 2-3 emails: what is new since you left, we fixed [common reason], offer to return. No guilt or desperation; personalize by cancellation reason; returning must be easy |

## Campaign emails

| Type | Trigger | Approach |
|---|---|---|
| Monthly roundup or newsletter | Monthly | Consistent day and time, scannable, mix of product tips, customer stories, education and news, one primary CTA. Unsubscribes keep the list healthy |
| Seasonal promotion | Calendar events (new year, fiscal year end, holiday sales, industry seasons) | 2-4 email burst: announcement, midway reminder, last chance |
| Product update | Major release | What is new, why it matters, how to use it (direct link), who asked for it. Target users who benefit or requested it first |
| Industry news roundup | Weekly or monthly | Curated links with your commentary and what it means for readers; best for B2B audiences who follow the industry |
| Pricing update | Price change | Announce 30-60 days ahead, remind at 14 and 7 days. Explain why, grandfather if possible, give options (annual lock-in, downgrade). Advance notice preserves trust |

## Program audit checklist

Mark each as present, missing or broken (for example no exit condition, stale copy, wrong trigger).

**Onboarding**
- [ ] New users series
- [ ] New customers series
- [ ] Key onboarding step reminders
- [ ] New user invite sequence

**Retention**
- [ ] Upgrade to paid sequence
- [ ] Upgrade to higher plan triggers
- [ ] Ask for review (timed after a success)
- [ ] Proactive support outreach
- [ ] Product usage reports
- [ ] NPS survey with score-based follow-up
- [ ] Referral program emails

**Billing**
- [ ] Switch to annual campaign
- [ ] Failed payment recovery sequence
- [ ] Cancellation survey
- [ ] Upcoming renewal reminders

**Usage**
- [ ] Daily, weekly or monthly summaries
- [ ] Key event and milestone notifications

**Win-back**
- [ ] Expired trial sequence
- [ ] Cancelled customer sequence

**Campaigns**
- [ ] Monthly roundup or newsletter
- [ ] Seasonal promotion calendar
- [ ] Product update announcements
- [ ] Pricing update communications

**Program hygiene**
- [ ] Every flow has an exit condition and a priority over promotional sends
- [ ] Unsubscribes and hard bounces sync to one suppression list shared with sales outreach
- [ ] Each flow has a named owner and a primary metric reviewed at least quarterly
