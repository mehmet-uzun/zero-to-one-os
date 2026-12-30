# Communicating debt

Translate by audience. Lead with the decision you need, not the metric.

## Engineering team
Frame as hotspots and costs of change, never as blame: "this module accounts for the most fix commits in 90 days; splitting it removes the most frequent merge conflict".

## Engineering manager
Cost in delivery terms: hours lost per sprint, bug rate in the affected area, number of blocked items. State the ask: capacity share and duration.

## Product
Debt as a velocity enabler: which planned features touch hotspots, how much the debt tax adds to their estimates, what ships faster after the fix.

## Executive (monthly, one page)

- Status: health index trend, one sentence.
- Business impact: delivery speed, quality risk, security findings (counts of critical and high).
- Recommendation: top 3 actions, each with the justification and timeline.
- Trend: items, high-priority items, points per kloc versus previous snapshot.
- Ask: capacity, dependencies, blockers.

Only quote money or hours you can derive from your own data (hours per sprint from the effort table, fix commits per month). Do not invent annual cost figures.

## Board level (quarterly)

Table of metric, current, target, trend: health index, critical issues, security findings, share of capacity spent on debt. Add one paragraph on whether debt is growing faster than it is paid down (use the velocity numbers from the dashboard).
