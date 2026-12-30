# Reading ad data without false conclusions (brand split and Google Ads reports)

Load before analyzing or reporting on an account, or before deciding to pause, keep or scale anything on low volume. Reports are partial by design and plausible by accident: default views omit data silently and small accounts produce numbers that look like findings.

## Brand vs non-brand (any channel with branded demand)
Split brand from non-brand before evaluating or optimizing anything.
- A branded query is demand that already exists. Cheap brand CPA or high brand ROAS reads existing awareness, not media efficiency.
- Report blended ROAS or CAC at the business level as the top-line health number (it is the honest view of the whole account and of assisted journeys).
- Set targets, bids and budgets against non-brand ROAS with brand stripped out. Optimizing on a blended figure lets brand conversions inflate it, so non-brand targets end up too loose and non-brand inefficiency hides behind brand.
- Never present a low brand CPA as a win unless incrementality is measured (for example a brand-campaign holdout). Without it, say "brand tracks demand already owned".
- Scaling headroom is judged on blended ROAS at business level, but the lever being moved is non-brand ROAS.

## What Google Ads data hides
| Trap | Rule |
|---|---|
| Search terms are a sample | Google withholds rarely searched queries; on low-volume accounts often 50-65% of clicks have no disclosed term. State "disclosed clicks of total clicks" (`withheld = total - disclosed`) with every claim about what a campaign buys. Pull the report unfiltered first: a `clicks > 0` filter plus a low limit hides most of it. Withheld queries cannot be recovered; analytics can show what sessions did (joined on click id), never what was typed. |
| Names are labels | An ad group name does not describe its keywords. Read the keyword list and search terms. |
| "Conversions" is several things | `conversions` counts primary actions (plus secondary ones a custom goal pulls in); `all_conversions` adds the rest. Segment by conversion action before calling anything a lead. Check each action's attribution model and click window. With few conversions, data-driven attribution credit is soft. |
| One ad group, several pages | Ads carry their own final URLs; stale pages stay in rotation. Check which destinations serve before judging a landing page. |
| Dates are click dates | A conversion recorded today may be dated a week earlier. Say "clicked on the 11th". |
| Duplicate campaign names | Usually expired experiment arms that keep an enabled status while serving nothing; check experiment type and serving status. |
| Change history is short | Field-level change events cover about 30 days, resource-level status about 90 days; older shifts may have no recoverable cause, so say so. Report which client made a change (web UI, API, script, automated rule, bulk upload, recommendations), not a guess at who or why. Editor changes are not returned. A repeating weekday and time pattern under one user is a scheduled job. |

## The window is not the picture
- Establish how long a unit has run before quoting efficiency; quote recent and lifetime when they diverge.
- Do not pool across configuration changes (bids, keywords, budget, ads, targeting): the window is several experiments averaged. Bid-only changes invalidate cost and volume comparisons but leave intent and audience questions readable.
- A bid strategy in learning is unreadable: do not judge or optimize it. Fixing a verified break (tracking down, wrong URL) still comes first. Stopping a campaign mid-learning is a strategic error, not a fix.

## Small numbers
Zero conversions in N clicks only rules out conversion rates at or above (95% confidence):

| Clicks | Rules out CVR at or above | Reading |
|---|---|---|
| 5 | 45% | Nothing; zero is the expected outcome |
| 10 | 26% | Still nothing useful |
| 30 | 10% | Can begin doubting a strong CVR |
| 50 | 6% | Meaningful for high-intent search |
| 100 | 3% | Underperforming if break-even CVR is above 3% |

Before calling spend wasted compute `break-even CVR = CPC / target CPA`. If it is below the plausible range for that traffic, the term is unmeasured, not failing. Estimate how long a readable sample takes at current click volume and give a date; "let it run" is honest only with a date. One conversion on one click proves no more than zero on five disproves.

## Stating findings
- Verified: pulled live this session, unfiltered, reconciled to a total. Inferred: reasoned from verified data. Stale: from a document or earlier session, carry its date ("as of the audit on the 2nd").
- Keep stale claims out of client-facing sentences unless labeled. Test before anything ships: can the client disprove it in a minute with their own access? Volunteer the limits (disclosed-clicks ratio, sample size, config changes) first.
- If a claim touches a landing page, open it; do not characterize it from the URL. Widgets loaded by script do not show in a static fetch.

| Sounds like | Usually |
|---|---|
| "Zero conversions" | True on the day the document was written |
| "Search terms are junk" | You see a fraction of the clicks |
| "Wasted $X on those terms" | Below any readable sample |
| "Performance declined in August" | Bids changed three times that month |
| "It got a demo" | It got a conversion; check which action |
| "Nobody touched it last quarter" | Change history covers 30 days |
