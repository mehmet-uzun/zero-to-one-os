# Error budget policy: <service>

This policy says what changes when the error budget burns. Without it the SLO changes nothing.

- SLOs covered: `<slo ids>`
- Owner: `<team>`
- Last reviewed: `<YYYY-MM-DD>` (review quarterly)

## States and actions

### Healthy: more than 50% of the budget left
- Normal shipping; feature flag ramps per plan.
- Chaos experiments per schedule.

### Caution: 25-50% left
- Risky changes get an extra reviewer.
- No new chaos experiments outside planned windows.
- Postpone non-essential migrations; check the budget trend daily.

### Critical: less than 25% left
- Deploy freeze for the service: only changes that improve reliability ship.
- Every release needs explicit owner sign-off.
- Chaos experiments paused; flag ramps paused at their current percentage.
- Budget status in the daily stand-up.

### Violated: budget exhausted
- Same day: stop the bleeding (rollback, kill switch, scale up).
- Within 48 hours: blameless postmortem published.
- Within 14 days: at least one follow-up shipped.
- Within 30 days: review whether the SLO target and window are still right.

## Recovery

Stay in Critical until the burn rate has stayed below 1 for 7 consecutive days and all postmortem follow-ups have shipped.

## Roles

| Role | Responsibility |
|---|---|
| Service owner | declares state changes, informs stakeholders |
| On-call | receives burn-rate alerts, first triage |
| Engineering manager | approves deploys during Critical and Violated |
| Reliability reviewer | checks the SLO target is still right each quarter |

## Exceptions

A freeze can be lifted for a specific change by the service owner and the engineering manager together, with the reason (security fix, regulatory, customer escalation) logged for the next review.

## Quarterly questions

1. Did we follow this policy when the budget burned?
2. Are the 50% / 25% thresholds right for this service?
3. Did the freeze and sign-off actually happen?
4. Does the SLO target need to change?
