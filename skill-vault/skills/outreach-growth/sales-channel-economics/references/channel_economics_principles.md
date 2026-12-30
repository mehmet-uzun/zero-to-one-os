# Channel economics principles

The principles behind `cost_to_serve_calculator.py`, `channel_roi_analyzer.py` and `channel_mix_optimizer.py`. The numbers are rules of thumb from published SaaS channel benchmarks and operator practice; when the user's data contradicts them, the data wins.

## 1. Unit economics per channel, never pooled

- LTV = (ARPA x gross margin) / churn, computed per channel with that channel's own churn.
- LTV / CAC of at least 3.0 is the floor for sustained channel investment.
- CAC payback of about 12 months is the SaaS target; enterprise tolerates about 18.
- Pooled metrics hide one channel funding another. Report every channel on its own line before any total.

## 2. Margin after load

- Partner-led channels typically run 5-10 gross-margin points below direct once the channel's own costs are loaded.
- Above roughly 100M ARR, partner-led businesses rarely let a single partner exceed about 40% of revenue; single-partner concentration risk dominates beyond that line. The optimizer's `max_partner_concentration_pct` encodes this.
- Mixed-motion companies (roughly 40-60% direct, the rest partner) tend to grow more efficiently than single-motion peers. Treat this as a prompt to test the other motion, not as a target.

## 3. Average ROI vs marginal ROI

- Marginal CAC rises non-linearly with spend: the first block of channel investment returns far more than the next. A channel funded past the point where the next dollar returns less than a dollar can still show a healthy average ROI.
- Decide on marginal ROI, report average ROI. `channel_roi_analyzer.py` models returns as `a x invested^b`; with b < 1 the marginal ROI is `b x average ROI` and the inflection is where that reaches 1.0. Fit b from the channel's own spend and return history whenever two or more points exist; the profile default is an assumption.

## 4. Value flow: the partner cut must be earned

- Every channel splits value between vendor, partner and customer.
- The partner's margin should be earned by work the partner actually delivers: lead generation, technical sale, implementation, first-line support. A tier label alone does not earn it.
- When the partner cut exceeds the value the partner delivers, the program is an economic transfer, not a channel.

## 5. MDF discipline

- Require attributable pipeline for every MDF dollar: target at least 5 dollars of attributable pipeline per 1 dollar of MDF within two quarters. Below 3:1, or untracked, the MDF is an unbudgeted discount line.
- Make MDF requests commit to pipeline targets before disbursement; reconcile quarterly.

## 6. Influence is not source

- Channel-sourced: the partner originated the opportunity and brought it unqualified. Channel-influenced: the partner touched a deal your team already had.
- Counting influenced deals as sourced overstates partner contribution (industry estimates run 25-40%) and inflates direct CAC at the same time. Keep influenced ARR out of channel returns (`influenced_arr` in the ROI input).

## 7. Conflict overhead is a cost

- Mature channel programs spend roughly 5-8% of channel-team time resolving direct-vs-partner conflicts. Put it on its own cost line (`channel_conflict_overhead`).

## 8. Channel maturity lens (heuristic)

| Stage | Channel share of revenue | LTV/CAC | Typical verdict |
|---|---|---|---|
| Discovery | < 15% | < 2x | DEFUND or EXIT unless a clear path exists |
| Scale | 15-35% | 2-3x | MAINTAIN |
| Optimization | 35-50% | 3-5x | DOUBLE-DOWN candidate |
| Mature | > 50% | any | check single-partner concentration first |

Use the lens to sanity-check the analyzer's verdict, not to replace it.

## How the scripts use these principles

- Verdict thresholds in `channel_roi_analyzer.py`: LTV ROI >= 3.0 for DOUBLE-DOWN, cash ROI against a profile target.
- Payback targets and LTV/CAC floors per profile in `channel_mix_optimizer.py`.
- Marginal ROI and the inflection point: section 3.
- MDF ratio and influenced-ARR exclusion: sections 5 and 6.
