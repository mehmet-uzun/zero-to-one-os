# Feature flags

A flag is a lifecycle, not an `if`: request, design, ship, ramp, clean up, archive. Flags that skip cleanup become debt: dead branches, stale defaults, untested paths.

## Four types

| Type | Purpose | Lifespan | Default in prod | Owner | Remove when |
|---|---|---|---|---|---|
| Release | hide unfinished or risky work while it ships | days to weeks (max 90 days) | off | engineer who added it | at 100% and stable for 7 days |
| Experiment | A/B or multivariate test | 2-8 weeks (max 60 days) | off (control) | product | test concluded, winner shipped |
| Operational | kill switch, degraded mode, load shedding | long-lived by design | on (normal path) | on-call / SRE | feature retired or replaced |
| Permission | entitlement per plan, role, account | permanent | off, granted by entitlement | product | plan or role retired |

Decision order: will it be at 100% within 90 days (release)? Is it an A/B test (experiment)? Is it a safety toggle (operational)? Is it an entitlement (permission; keep it in the entitlement or account system, not in a flag service)? If none fits, you do not need a flag: ship directly or use configuration.

Only release and experiment flags belong on the debt watchlist (`scripts/flag_debt_scanner.py --keep <operational-flag>` excludes the others).

## Design rules

- Registry entry before code: name (kebab-case, descriptive), owner (a person or rotation, not "the team"), type, kill switch, dashboard, cleanup criteria. Template: [../assets/flag_request_template.md](../assets/flag_request_template.md). `scripts/kill_switch_audit.py` fails the PR when an entry is missing.
- One decision point at the module boundary:
  ```python
  if flags.is_enabled("new-checkout", user):
      return new_checkout(request)
  return legacy_checkout(request)
  ```
  not the same check scattered through a function.
- Safe default when the flag source is unreachable: off for release and experiment flags; the current normal path for operational flags.
- Test both branches. Ship at 0% in production, on in development and staging.
- Wrap the flag source behind a small interface (`is_enabled(name, context)`, `get_value(name, default, context)`) so switching the backing store means one new adapter, not edits at every call site.

## Choosing where flags live

Decide by need, simplest first; the method does not require any paid service.

| Situation | Choice |
|---|---|
| Fewer than about 50 flags, on/off only, one team | Configuration file or environment variables in the repo; a flag change is a reviewed config deploy |
| Percentage rollouts, user or cohort targeting, changes without redeploy | Self-hosted open-source flag service, or a hosted one if the team prefers |
| Built-in experiment statistics needed | A flag service with experimentation, or flags plus your own analysis pipeline |
| Audit log required (who changed which flag when) | Any option with an audit trail; config-in-git gives one for free |
| Data residency or air-gapped environment | Config file or a self-hosted service |

Before adopting a service: estimate flag count for the next 12 months, list the targeting dimensions, confirm SDKs exist for every language in the stack, measure evaluation latency (local evaluation preferred), confirm the failure mode is default-to-safe, and run a short proof of concept against real traffic.

Config-file example:
```yaml
# config/flags.yaml
flags:
  new-checkout: { enabled: false, percent: 0, owner: payments-oncall }
  disable-recommendations: { enabled: false, owner: sre-oncall }   # operational kill switch
```

## Kill switch design

1. Name the failure modes and thresholds: latency (which percentile, how much over baseline), error rate, a business metric.
2. Wire each to an action: manual (dashboard link plus runbook step) and, where possible, automated (the alert flips the flag to 0%). Prefer the SLO burn-rate alert as the trigger when an SLO exists.
3. Test the switch in staging before the production ramp: flip on, observe; flip off, observe recovery.
4. Record it in the registry; the audit checks that it is written down.

## Cleanup

Release flag at 100% for 7 days without incident:
- delete the conditional and the old branch, keep the new one;
- delete the flag from the flag store or config (not just from code);
- run the tests;
- mark the registry entry archived with date and PR link.

Run `scripts/flag_debt_scanner.py --repo . --max-age-days 90` regularly (quarterly at least). Common misses: flag removed from code but left in the store, both branches deleted, registry not updated, tests not re-run.

## Lifecycle limits

| Step | Max | When exceeded |
|---|---|---|
| Request to ship | 30 days | ask the owner; close the request if stale |
| Ship to ramp start | 7 days | ask the owner |
| Ramp to 100% (release) | 30 days | pause and review |
| 100% to cleanup | 30 days | the debt scanner reports it |

## Anti-patterns

- A permanent flag checked in 50 places (it is configuration or an entitlement).
- A flag without an owner; reassign within 30 days when the owner leaves, or remove it.
- No documented kill switch, so nobody can turn the feature off during an incident.
- An experiment running for months without a decision.
- Flags for cosmetic changes that a normal deploy covers.
