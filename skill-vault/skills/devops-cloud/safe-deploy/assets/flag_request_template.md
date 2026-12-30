# Feature flag request

Fill in every section before opening the PR that adds the flag. The registry entry (last section) is what `scripts/kill_switch_audit.py` checks.

## Basics

- Name: `<kebab-case-name>` (e.g. `new-checkout-flow`)
- Owner: `<named person or on-call rotation>`
- Type: [ ] release  [ ] experiment  [ ] operational  [ ] permission
- Created: `<YYYY-MM-DD>`
- Expected removal: `<YYYY-MM-DD>` or `permanent` (operational and permission only)

## Why a flag and not a plain deploy?

(risky path, gradual rollout, A/B test, kill switch needed, compliance)

## Rollout plan

Paste the output of `scripts/rollout_planner.py`.

## Kill switch

- Trigger: `<concrete signal>` (e.g. 5xx rate > baseline + 1pp for 5 min, or the SLO fast burn-rate alert)
- Method: [ ] manual (who, where)  [ ] automated (alert flips the flag to 0%)
- Runbook: `<link>`
- Tested in staging on: `<date>` (flip on, observe; flip off, observe)

## Monitoring

- Dashboard: `<link>`
- Metric 1: baseline `<value>`, abort at `<value>`
- Metric 2: baseline `<value>`, abort at `<value>`

## Code

- Single decision point: `<file:line>` (one `if` at the module boundary, not scattered checks)
- Default when the flag service is unreachable: `<off for release/experiment flags>`
- Tests: [ ] flag on  [ ] flag off

## Cleanup criteria

(e.g. at 100% for 7 days with no incident: delete the conditional and the old branch, delete the flag config, archive the registry entry)

## Registry entry (copy into docs/feature-flags.md)

```markdown
## <flag-name>
- Owner: <owner>
- Type: <release|experiment|operational|permission>
- Kill switch: <trigger and method>
- Dashboard: <link>
- Cleanup: <criteria and date>
```

## Pre-merge checklist

- [ ] `python3 scripts/kill_switch_audit.py --repo . --flag-doc docs/feature-flags.md` passes
- [ ] Abort criteria are numbers, not adjectives
- [ ] Owner can change the flag in the flag store or config
- [ ] Flag ships at 0% in production
