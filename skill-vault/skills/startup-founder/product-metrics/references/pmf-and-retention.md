# Retention curves and the PMF call

## Reading the curve (compare curves across cohorts, never one point)

| Shape | Reading | Likely cause | Action |
|---|---|---|---|
| Flat after an early drop (plateau above zero) | PMF signal: a core audience keeps coming back | Real recurring value | Grow acquisition; protect the plateau |
| Smiling (curve rises after the trough) | Strong PMF signal: resurrection or habit formation | Reactivation loops, compounding value | Study what brings them back; amplify |
| Sharp early drop, low plateau | Weak PMF or onboarding mismatch | First value not reached | Fix activation before acquisition |
| Decaying toward zero | No PMF | Value not recurring | Do not scale; revisit the problem and segment |
| Flattening at a low level | Occasional-use product | Wrong value metric or wrong frequency expectation | Redefine the active event and the cadence |
| Newer cohorts above older ones | Onboarding or positioning changes work | | Keep the change; check seasonality |

Always report cohort size next to each rate; small cohorts (under about 30 users) swing widely. Use the cohort matrix, not a blended average, and split by plan, channel, segment.

## PMF decision

Output exactly one of BEFORE, APPROACHING, AFTER (Turkish: ÖNCE, YAKLAŞIYOR, SONRA), with a confidence level and a single next step.

| Verdict | Evidence required |
|---|---|
| Before PMF | Decaying curves, activation below plan, interviews show no urgent problem, survey well below 40% |
| Approaching PMF | Plateau forming in some segments, retention improving cohort over cohort, survey 25-40%, one segment clearly stronger |
| After PMF | Flat or smiling curves in multiple cohorts, survey at or above 40%, organic growth or referrals, demand outpaces supply |

Rules:
- Retention is the dominant signal. Surveys and enthusiasm never override a decaying curve.
- A mixed or unclear signal stays at "approaching", never "after".
- Name the single next step (for example "double down on segment X onboarding", not a list of ten).

## PMF survey

Ask active users: "How would you feel if you could no longer use the product?" (very disappointed, somewhat disappointed, not disappointed, no longer use). Benchmark: 40% or more answering "very disappointed" is the usual PMF threshold. Segment the answers: the "very disappointed" group's profile is your target segment. Need a few dozen responses from users who experienced the core value; a survey of drive-by signups is noise. If it is below 40%, read the open answers of "somewhat disappointed" users to find the missing benefit.

## Stage KPI sets

| Stage | KPIs |
|---|---|
| Pre-PMF | Activation rate, week-1 retention, time to first value, problem-solution interview score |
| Growth | Funnel conversion per stage, monthly retained users, feature adoption in new cohorts, expansion proxies |
| Mature | Retention depth, power-user share, churn risk indicators by segment, revenue-linked product metrics |

## North star

A good north star is a leading value metric: it reflects value delivered to the user, moves when the product improves, predicts sustainable growth, and is understood across functions. It must have an input tree (the levers that move it: acquisition quality, activation, depth of engagement, retention durability). Revenue and vanity counts (total signups, pageviews) are not north stars.

Examples: collaboration tool, weekly active teams completing the core workflow; marketplace, successful transactions per active buyer; content product, qualified hours consumed.

## Funnel verdicts

Do not call a conversion rate "good" or "bad" without a comparison band: your own previous period or cohort, a segment comparison, or a published benchmark for the product type and traffic source. State which band you used.

## Instrumentation check

Before analysis, verify the events behind the success metric exist and fire: the event is defined in the tracking plan, shipped in the code, visible in raw data for a recent test user, deduplicated, and tied to the same user identifier across steps. If an event is missing, the first deliverable is the instrumentation task, not a metric.
