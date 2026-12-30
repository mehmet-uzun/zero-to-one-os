# Price increase rollout

A price change is a rollout, not a switch. Model it first: `python3 scripts/price_increase.py --customers N --arpu X --increase 0.15 [--churn-pct C] [--trial-to-paid T]`. Break-even retention is 1/(1+increase): a 15% rise breaks even at 87% of the affected customers retained. The 80% and 70% scenarios are stress cases, not forecasts.

## Strategies
1. New customers only (grandfather existing).
2. Delayed increase announced 3-6 months ahead.
3. Tie the rise to shipped value (new features).
4. Restructure the plans.

## Sequence
1. **Test on new customers first.** No anchor and no relationship at stake, so a clean read on acceptance of the number.
2. **Do not reflexively grandfather forever.** Run the math: a customer paying 50 who should pay 250 is a 2,400 per year gap, subsidized indefinitely.
3. **Waves.** Move 5-10% of the existing base, watch churn and support volume for a full billing cycle, then expand in staggered waves with an off-ramp.
4. **Communicate the why months ahead with a soft landing**: lock the old price on annual upgrade, extended grace window, or an added benefit. Name what changed in value.
5. **Read the result** with the experiment-program skill's method: pre-set the churn and conversion thresholds, compare against a holdout, judge on net MRR and retention, not on announcements.

Expect some churn; those who leave over a justified increase are usually the least profitable, highest-support, most price-sensitive accounts.

## Signals the tool flags unasked
Trial-to-paid above 40% (likely underpriced, test a 20-30% rise on new customers); monthly churn above 5% (fix churn first); price unchanged 2+ years; a price that never meets resistance.
