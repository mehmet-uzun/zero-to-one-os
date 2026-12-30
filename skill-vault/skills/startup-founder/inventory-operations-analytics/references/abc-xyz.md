# ABC-XYZ segmentation

Value says where the money is. Variability says whether forecasting, buffering or restructuring can work. Never output a classification without the policy that follows from it.

## Required data

Per-SKU demand history (`sku`, `period`, `qty`) over 12+ periods and a unit value (`unit_price` or cost). Without unit value, ABC degrades to a volume ranking: say so and ask for prices before drawing conclusions about money. Prefer margin contribution over revenue when both exist, so high-revenue low-margin items do not absorb attention.

## Steps

1. **ABC on annual value.** Rank by annual consumption value. Cumulative 80% is A, the next 15% is B, the rest is C. Report the concentration actually found ("15 SKUs = 80%"), not the 20/80 folklore.
2. **XYZ on variability.** CV = std / mean of period demand per SKU. Defaults: X < 0.5, Y 0.5 to 1.0, Z >= 1.0. These are conventions: look at the CV histogram for natural breaks and state the thresholds used. Compute CV on de-seasonalized, de-promoted demand where possible, so a seasonal item that is predictable within its pattern is not punished.
3. **Intermittent demand is Z regardless of CV arithmetic.** An item with structural zero periods (more than about 25% zeros) has mean-based CV that understates its risk; classify it Z and do not use the normal-formula safety stock for it.
4. **Build the 9-box** with SKU count and value share per cell. Value share is what makes managers act.
5. **Attach the policy per cell** (adapt the wording to the context):

| Cell | Policy |
|---|---|
| A-X | Tight forecasting pays. Low buffer, frequent review, automated replenishment. |
| A-Y | Forecast plus a healthy buffer. Investigate the variability drivers. |
| A-Z | Do not chase forecasts. Strategic buffer, lead-time negotiation, or make-to-order. Human review every cycle. |
| B-X, C-X | Min-max autopilot. Withdraw planner attention. |
| B-Y | Standard buffer, periodic review. |
| B-Z | Buffer or longer promise dates. Check whether the variability is self-inflicted (promotions, batching). |
| C-Y | Min-max with generous review period. |
| C-Z | Rationalization shortlist: kill, consolidate, or on-demand sourcing. |

6. **Name the reallocation.** The deliverable is planner hours and buffer money moving between cells. State which cells gain and which lose attention, and by how much if the data allows.
7. **Validate.** Cell value shares must sum to 100%. Spot-check two SKUs' classifications against their raw series before presenting.

## Pitfalls

- ABC computed on quantity while unit values differ 10x or more ranks the wrong items.
- Self-inflicted variability (order batching, month-end pushes, promotions) shows up as Z. Flag it as a process fix, not a demand fact.
- Classifications rot. Re-run quarterly and track cell migrations.
- A "C-Z is 60% of SKUs" result usually signals assortment bloat, not a planning problem.

## Output

1. The 9-box (counts and value share per cell).
2. Policy table for each occupied cell.
3. Attention-reallocation paragraph (from where, to where).
4. Rationalization shortlist: top C-Z items by holding cost or shelf age, if the data allows.
