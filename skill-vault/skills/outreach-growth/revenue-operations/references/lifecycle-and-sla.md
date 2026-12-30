# Lifecycle stages, SLAs and recycling

Templates for lead lifecycle stages, MQL criteria by go-to-market motion, handoff SLAs, rejection codes, recycling, closed-lost revival and learning the ICP from decisions.

## Stage templates

| Stage | Entry | Exit | Owner | On entry |
|---|---|---|---|---|
| Subscriber | Opted in to content; no company info needed | Gives company info, visits 3+ pages in a session, or downloads gated content | Marketing (automated) | Newsletter nurture; start engagement score |
| Lead | Name, email and company known (form, enrichment or import) | Crosses MQL threshold, or manually qualified | Marketing | Enrich (size, industry, role); start scoring; topic nurture |
| MQL | Fit AND engagement thresholds met, or a high-intent action (demo request, pricing page plus form) | Accepted (SQL), rejected with reason code (recycled), or SLA missed (escalated) | Marketing to Sales | Instant alert to the assigned rep; follow-up task with SLA timer; pause marketing nurture; attach recent activity |
| SQL | Rep had a qualifying conversation; at least 2 of budget, authority, need, timeline confirmed | Opportunity created with a value, or disqualified with reason code | Sales (SDR or AE) | Update stage; notify AE if SDR-qualified |
| Opportunity | Opportunity record with value, close date and stage | Closed won or closed lost | Sales (AE) | Pipeline reporting; deal tasks; notify CS when close is likely |
| Customer | Closed won, contract signed, payment terms set | Expands, renews or churns | CS / Account management | Onboarding; CS owner; kickoff within 2 business days; remove from all sales sequences |
| Evangelist | High satisfaction score or active referrals; agreed to case study, testimonial or referral program | Ongoing participation | CS and Marketing | Advocacy program; case study request (with permission) |

## MQL criteria by motion

An MQL needs both fit (who they are) and engagement (what they do). Neither alone qualifies.

### Product-led (fit 40% / engagement 60%, threshold 65)

| Fit | Points | Engagement | Points |
|---|---|---|---|
| Company size 10-500 | +15 | Created free account | +15 |
| Company size 500-5000 | +20 | Completed onboarding | +20 |
| Target industry | +10 | Used core feature 3+ times | +25 |
| Decision-maker role | +15 | Invited a team member | +20 |
| Uses a complementary tool | +10 | Hit a usage limit | +15 |
| | | Visited pricing page | +10 |

### Sales-led enterprise (fit 60% / engagement 40%, threshold 70)

| Fit | Points | Engagement | Points |
|---|---|---|---|
| Company size 500+ | +20 | Requested demo | +25 |
| Target industry | +15 | Attended webinar | +10 |
| VP+ title | +20 | Downloaded whitepaper | +10 |
| Budget authority confirmed | +15 | Pricing page 2+ visits | +15 |
| Uses a competitor | +10 | Engaged with sales email | +10 |

### Mid-market balanced (fit 50% / engagement 50%, threshold 60)

| Fit | Points | Engagement | Points |
|---|---|---|---|
| Company size 50-1000 | +15 | Demo request | +25 |
| Target industry | +10 | Free trial signup | +20 |
| Manager+ title | +15 | Pricing page visit | +10 |
| Target geography | +10 | 2+ content downloads | +10 |
| | | 3+ email clicks | +10 |
| | | Webinar attendance | +10 |

## SLA templates

### MQL to SQL

| Metric | Target | Escalation |
|---|---|---|
| First contact attempt | Within 4 business hours | Alert the sales manager at 4 hours |
| Qualify or reject decision | Within 48 hours | Auto-escalate at 48 hours; reassign |
| Meeting scheduled if qualified | Within 5 business days | Flag in weekly pipeline review |

### SQL to opportunity

| Metric | Target | Escalation |
|---|---|---|
| Discovery call done | Within 3 business days of SQL | Alert the AE's manager |
| Opportunity created | Within 5 business days of SQL | Pipeline review flag |

### Opportunity to close

| Metric | Target | Escalation |
|---|---|---|
| Proposal delivered | Within 5 business days of the demo | Manager alert |
| Deal stale in stage | 2x the average days for that stage | Pipeline review flag |
| Close date pushed 2+ times | Immediately | Forecast review and re-qualification |

## Rejection reason codes

| Code | Reason | Recycle action |
|---|---|---|
| FIT-01 | Company too small | Nurture; re-score if the company grows |
| FIT-02 | Wrong industry | Archive; do not recycle |
| FIT-03 | Wrong role or no authority | Nurture; watch for org changes |
| ENG-01 | No response after 3 attempts | Recycle to nurture in 90 days |
| ENG-02 | Interested, bad timing | Recycle; re-engage in 60 days |
| QUAL-01 | No budget | Recycle in 90 days |
| QUAL-02 | Locked in with a competitor | Recycle; trigger before their contract renewal |
| QUAL-03 | Not a real project | Archive; do not recycle |

A rejection without a code is not allowed: the code is what makes recycling and scoring calibration possible.

## Recycling workflow

1. Sales rejects the MQL with a reason code.
2. Lifecycle stage becomes "Recycled".
3. The lead enters a recycling nurture (lower frequency than the first nurture: every two weeks or monthly, insights and case studies, 6 months, then archive if silent).
4. Engagement score resets to baseline; fit score is kept.
5. If the lead crosses the MQL threshold again, it routes to sales flagged "Recycled MQL".
6. Track recycled-MQL conversion separately from first-time MQLs.

## Closed-lost revival

Score dead deals before re-opening them; not every loss deserves a second touch.

| Component | Max points | Rule |
|---|---|---|
| Time since close | 35 | Weight x 35. 60-90 days = 1.0 (sweet spot); 91-180 = 0.8; 181-365 = 0.6; 366-540 = 0.4; older = 0.2 and only with an engagement trigger; under 60 days = 0.2 (still raw) |
| Deal value | 30 | Value normalized to the largest candidate x 30 |
| Loss reason | 20 | timing 1.3, not ready 1.25, budget 1.15, price 1.1, internal change 1.05, no decision 1.0, competitor 0.7, no need 0.5, bad fit 0.3 (capped at 1.0, x 20; unknown reason 0.5) |
| Engagement trigger | 15 | Recent site visit, email engagement, new stakeholder, funding or hiring signal |

Work the top of the list. Keep an exclusion list (customer asked not to be contacted, legal or relationship reasons) and honor it before scoring. Revival messages are drafts for human review; sending goes through the outbound send controls.

## Learning the ICP from decisions

When reps approve or reject prospects (or leads), learn from the decisions instead of guessing:

1. Wait for at least 30 approved samples per source type (cold, trigger-based, warm, revival); below that, report "insufficient data".
2. Industries holding 10% or more of approvals: recommend targeting.
3. Industries holding 30% or more of rejections and under 5% of approvals: recommend excluding.
4. Company size and revenue: the 10th to 90th percentile of approved records sets the recommended range.
5. Titles: the most frequent approved titles.
6. Report the approval rate per source as the confidence figure.

Treat these as recommendations for the scoring model and routing rules, then run the readback loop before promoting them.
