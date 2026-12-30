# Modes: review and monitor (read-only)

## Review (weekly or monthly scorecard)
1. Check which sources are actually connected or supplied. Request the missing export; do not report a failed call as a finding.
2. Use the most recent complete equivalent window against the one before. Keep currency, conversion definition, attribution window and reporting lag visible for every source.
3. Verify tracking before treating CPA, ROAS or revenue as decision-grade.
4. Split CPA and ROAS into brand and non-brand wherever branded search or demand exists; a low brand CPA is not efficiency (see [reading-ad-data.md](reading-ad-data.md)). Build the scorecard per platform: spend, qualified conversions, CPA, attributable revenue and ROAS where available, link CTR, pacing against the declared budget, each compared with the prior window. Name a driver only when data supports it.
5. Lead with the decision: strongest contributor, largest risk, one next action. Separate confirmed fact from inference. Missing tracking is a blocking limitation, not a zero.
6. Do not publish an unqualified blended CPA or ROAS. If an aggregate helps, state the definition, source, spend-weighted formula and included channels.
7. End with exactly one of: `hold`, `investigate <what>`, or one proposed action routed to optimize mode.

Weekly checklist: spend vs budget pacing; CPA and ROAS vs targets (margin-adjusted, not only platform-reported; brand and non-brand shown separately, optimization targets on non-brand); top and bottom ads; audience breakdown; frequency; landing-page conversion rate; blended CAC against platform CPA.

## Monitor (two or more snapshots)
1. Load snapshots with compatible account, timezone, currency, metric and attribution definitions.
2. Check freshness and finalization windows before comparing periods.
3. Separate expected learning, seasonality, reporting latency and planned changes from unexplained anomalies. Flag objects whose budget, bid strategy, optimization event or status changed inside either window so a change-driven move is reported with its cause.
4. Cross-session anomaly rule: compare each campaign's last 7 complete days with its prior 28 complete days in the same read. No local baseline file; live data is the baseline. Without an account-specific band, rank the largest movements as triage signals, not failures.
5. Evaluate pacing, delivery, conversion quality, unit economics, creative fatigue (frequency and CPM rising together is the classic signature; test it before budget moves), tracking health, policy status, changed objects.
6. Return observations, confidence, likely causes, required investigation, decision thresholds. Do not mutate.
7. Log failures as follow-up tasks.

Do not alert on percentage changes with trivial denominators or incomparable windows. State when the evidence cannot separate noise from a material change.

## Performance review output
`Verdict` (hold, investigate, act), `Scorecard`, `Largest risk`, `Evidence limits`, `Next action with owner and date`.
