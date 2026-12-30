# Mode: optimize

Diagnose first, propose the narrowest reversible change, record the hypothesis, review later. All writes go through mutation-gate.md.

## Diagnose before cutting
Verify the conversion signal, period completeness, spend volume, attribution model and recent account changes. Spend with no recorded conversion can mean broken tracking or immature data; it is a hypothesis until signal and volume support an intervention. Check landing page and operational failures before blaming targeting.

Classify the bottleneck (one primary, others secondary):

| Class | Signals | First move |
|---|---|---|
| Query or audience quality | irrelevant queries, high spend on non-converting segments | review search terms or audience report, then exclusions |
| Creative fatigue | frequency up, CTR down, CPM rising together | refresh concepts, not budget |
| Delivery or rank | low impression share lost to rank, low delivery | message, quality, bid |
| Budget constraint | impression share lost to budget while marginal return holds | measured budget step |
| Landing-page mismatch | healthy CTR, weak CVR across several groups | message match, speed, form friction |
| Tracking | duplicates, gaps, platform vs source disagreement | fix measurement; pause scaling |
| Economics | ROAS under break-even with sound tracking | offer, price, margin, then structure |

Lever notes: if CPA is high check the landing page first, then audience, creative, relevance, bid strategy. If CTR is low it is creative, audience match or fatigue. If CPM is high it is audience too narrow, competition or weak creative fit.

## Reversible order
1. Exclude an irrelevant query, placement or audience.
2. Pause the narrowest losing unit.
3. Adjust budget or bid in a measured step.
4. Only then change structure.

Reallocation: show current and proposed allocation, keep the same total unless the operator approves an increase, state the observable hypothesis.

## Rules
- Do not declare a loser from a few clicks. Set the threshold from the target CPA, conversion lag and channel role. Keep upper-funnel and assisted value in view; do not judge everything by last click.
- Units in a learning state get no edits unless the change helps them exit learning faster. Compliance, tracking or runaway-spend events override the freeze.
- Negative keywords: never name or invent candidates without a search-terms report and an overblocking review. Without the report, request it and describe the review method; list no terms, not even "common" ones.
- Cold prospecting saturation (high frequency, rising CPM): rotate fresh seeds or creative before adding budget.
- Learning-limited units for over a week: consolidate or move the optimization event to a higher-volume one.
- In-platform ROAS far from blended or ecommerce ground truth: flag attribution drift, run a holdout before scaling.
- Ad-to-page continuity: mirror the winning ad promise in the page headline; keep at least 3 tests running across the funnel (optional heuristic).
- A small account often needs a watch note, not a mutation.

## Change record (each proposal)
`Scope and IDs | current value | proposed value | daily and monthly money exposure | rationale and evidence | hypothesis | success metric | guardrail metric | review date | reversal condition`
Then hand to the mutation gate. After approval and apply, read back; review on days 3, 7 and 14 (monitoring defaults, not evidence thresholds).
