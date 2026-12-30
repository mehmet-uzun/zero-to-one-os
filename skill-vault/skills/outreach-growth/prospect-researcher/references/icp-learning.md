# Learning the ICP from approve and reject decisions

The first ICP is a guess. Once the user has reviewed lists (approved a lead for outreach, skipped it) and outreach has results, refine the ICP from those decisions instead of from opinion.

## Data

A CSV of past leads with at least: `decision` (approved or rejected), `industry`, `size` (employees) or `size_band`, `title`, `source` (cold, trigger, warm, demand-signal, revival). Treat later outcomes as approvals when present: sent, replied, meeting and won count as approved; skipped and wrong-person count as rejected.

## Method

1. Group by source type; channels behave differently.
2. Require at least 30 approved leads in a group before recommending changes. Below that, report "not enough data" and the count.
3. **Include**: industries holding 10% or more of approvals.
4. **Exclude**: industries holding 30% or more of rejections while under 5% of approvals.
5. **Size sweet spot**: the 10th to 90th percentile of approved headcount.
6. **Titles**: the most frequent approved titles (top 8); note seniority levels that are mostly rejected.
7. Report the approval rate per source type.

## Output (append to the report, do not change the ICP silently)

```
ICP learning note (<date>, n approved=<a>, n rejected=<r>)
- Add: <industries / titles> (evidence: <share of approvals>)
- Remove: <industries> (evidence: <share of rejections vs approvals>)
- Size: <p10>-<p90> employees (was <old range>)
- Approval rate by source: cold <x%>, trigger <y%>, warm <z%>
- Not enough data: <groups below 30 approvals>
```

The user decides whether the ICP changes. Re-run the analysis quarterly or after every few hundred decisions.
