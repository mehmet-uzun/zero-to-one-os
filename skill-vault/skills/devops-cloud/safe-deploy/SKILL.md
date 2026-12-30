---
name: safe-deploy
description: "Ship a change to production safely: rolling, canary or blue-green, readiness checks, approval, live revision verification, staged rollout with abort criteria, rollback vs forward fix, feature flags, kill switch. Türkçe: üretime dağıtım, canary, feature flag, deploy geri alma."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Safe deploy

Get a change into production with a strategy that matches its risk: readiness gates, explicit human approval, deploy, proof that production serves the new revision, a staged ramp with numeric abort criteria, and a decided path back (rollback or forward fix). Feature flags decouple deploy from release and give a kill switch.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/rollout_planner.py --help`.

## When to use

- Deploying an application, service or static site to production (or a production-like environment).
- Choosing between rolling, blue-green, canary, feature flag or recreate for a change.
- Planning a staged rollout or flag ramp with hold times and abort criteria.
- Adding, ramping, auditing or removing feature flags; designing a kill switch.
- A schema or API change must ship without downtime, or a service cutover (strangler fig, parallel run) is planned.
- Deciding whether to roll back or fix forward after a bad deploy.

## When not to use

- Writing or fixing the CI workflow YAML itself: ci-pipelines.
- Only checking whether production is healthy right now, without deploying: the prod-health-check agent recipe.
- A live outage is already in progress: the `/incident-response` command (it uses this skill's rollback steps).
- Writing the migration files: the schema migration method. Container, cluster or IaC configuration: container-images, container-orchestration, infra-as-code.
- Version numbers, changelogs and release tags for a package: the changelog and release method.

## Steps

1. **Load the deploy configuration.** Read the `## Deploy configuration` block in the project's instructions file. If it is missing, detect the platform, ask only for missing values (production URL, version and health endpoints, deploy, status and rollback commands), show the block and write it after the user confirms. Template: [references/readiness-and-verification.md](references/readiness-and-verification.md). Never print secrets while detecting.
2. **Classify risk and pick the strategy.** Backward-compatible app change: rolling. Atomic cutover or infrastructure change: blue-green. High-risk path with enough traffic: canary. Exposure control or kill switch needed: feature flag. Recreate only where downtime is acceptable. Decision table and mechanics: [references/strategies.md](references/strategies.md).
3. **Run the readiness gate; stop on the first failure.** Tests green on the exact commit, clean working tree, branch up to date, build succeeds, no critical vulnerable dependencies, monitoring in place, then the two machine gates:
   ```bash
   python3 scripts/compatibility_checker.py --before schema_before.json --after schema_after.json --type database   # or --type api
   python3 scripts/rollback_generator.py --input plan.json --output "$TMPDIR/rollback-runbook.md"
   ```
   Compatibility must exit 0 (or every breaking item accepted in writing by the owner via `--accepted`); the rollback gate must exit 0 (every phase has rollback and verify; destructive steps have a restore point). Full checklist: [references/readiness-and-verification.md](references/readiness-and-verification.md). Migration patterns: [references/rollback-and-migrations.md](references/rollback-and-migrations.md).
4. **Plan the ramp and abort criteria.** Measure the current baseline first; never put assumed numbers in a plan.
   ```bash
   python3 scripts/rollout_planner.py --strategy canary --bake-minutes 15
   python3 scripts/rollout_planner.py --strategy ring --population 100000 --duration-days 14 --abort-if "<from baseline or SLO burn-rate alert>"
   ```
   For flags: classify the type, write the registry entry before code ([assets/flag_request_template.md](assets/flag_request_template.md)), and make `python3 scripts/kill_switch_audit.py --repo . --flag-doc docs/feature-flags.md` pass. Ramp shapes, abort table and timing rules: [references/rollout-and-abort.md](references/rollout-and-abort.md); flag lifecycle: [references/feature-flags.md](references/feature-flags.md).
5. **Ask for approval.** A production deploy is an irreversible external action. Present one approval packet and wait for an explicit yes: what (commit or artifact, change summary), where (environment, URL), strategy and ramp steps, abort criteria, exact rollback command, timing (no 100% on Friday afternoon, no weekend or holiday step without owner approval and on-call). Deploying from a non-default branch needs its own explicit confirmation.
6. **Tag and deploy.** Tag the commit (`git tag deploy-<env>-$(date -u +%Y%m%d-%H%M)`), run the configured deploy command, capture the new revision id. Watch it happen; do not walk away.
7. **Verify live.** The deploy is done only when production serves the new revision and is healthy:
   ```bash
   scripts/verify_live.sh https://app.example.com "<revision>"
   ```
   Then smoke the key flows, compare error signatures and rates with the pre-deploy baseline (the prod-health-check agent recipe does a fuller read-only pass), and for static sites check content and one deep SPA route. If verification fails, the change is not deployed: go to step 9.
8. **Ramp.** Advance a step only when every abort criterion stayed clear for the whole hold; inconclusive or missing metrics mean stop, not pass. Off-hours do not count toward bake time. After 100%, watch at 5 minutes, 15 minutes, 1 hour and the next day.
9. **On an abort trigger: roll back or fix forward.** Use the decision matrix (roll back first when unsure and no irreversible data change happened; fix forward when migrations already changed data that old code cannot read). Run the runbook's rollback command, then verify the previous revision is live with `scripts/verify_live.sh`. If users are affected, hand over to `/incident-response`.
10. **Record and clean up.** Update the deploy log or state document with the confirmed revision only after live verification, in the same run. Report in the format in the readiness reference, always including the rollback command. Remove release flags 7 days after 100% and run `python3 scripts/flag_debt_scanner.py --repo . --max-age-days 90` regularly.

## Verification

- The version endpoint returns the shipped revision and the deep health endpoint returns 200 (`scripts/verify_live.sh` exit 0), captured in the report. A deploy command's exit code alone is never reported as success.
- Tag `deploy-<env>-<timestamp>` exists for the deployed commit (`git tag --list 'deploy-*'`).
- Abort criteria stayed clear through each hold and the 5 min / 15 min / 1 h windows; metric values recorded against the measured baseline.
- Gates passed: compatibility checker exit 0 or owner-accepted items listed; rollback generator exit 0; kill switch audit exit 0 for flag changes.
- The rollback path was tested in staging for this kind of change (flag flipped off, selector switched back, or `rollout undo` run).
- Self-check of the bundled tools: `python3 scripts/compatibility_checker.py --before assets/schema_before.json --after assets/schema_after.json` exits 2 with a rename hint, and `python3 scripts/rollback_generator.py --input assets/rollback_plan_example.json` exits 0.

## Pitfalls

- "Exit 0" reported as "deployed" while the platform still serves the old revision or the new image crash-loops on its first real request.
- Shallow `/ping` health checks that pass while dependencies are down; liveness probes that restart every pod during a dependency outage.
- Destructive migrations in the same release as the code change: rollback then leaves schema and code mismatched. Expand, migrate, contract across releases.
- Canary analysis that hangs or promotes when the metric query returns no data; set an inconclusive limit.
- Comparing canary metrics against last week instead of the stable fleet in the same window; canaries on low traffic that cannot reach significance.
- Advancing a ramp on schedule while a metric is slightly off; the next step exposes far more users.
- Manual-only kill switches nobody can find during an incident; kill switch never tested in staging.
- Flags removed from code but left in the flag store (or the reverse); both branches deleted in cleanup.
- Updating the state document before live verification, or deferring it to later.
- Static sites: SPA deep links 404, absolute asset paths under a sub-path, case-sensitive file names, DNS or CDN delay mistaken for failure.

## References

- [references/strategies.md](references/strategies.md): choosing a strategy; rolling, blue-green, canary mechanics; static sites.
- [references/rollout-and-abort.md](references/rollout-and-abort.md): ramp shapes, abort criteria table, per-step checks, verification windows, timing rules.
- [references/feature-flags.md](references/feature-flags.md): flag types, design rules, where flags live, kill switch design, cleanup.
- [references/rollback-and-migrations.md](references/rollback-and-migrations.md): rollback vs forward fix, rollback commands, expand-contract, cutover patterns, reconciliation.
- [references/readiness-and-verification.md](references/readiness-and-verification.md): deploy configuration block, readiness gate and checklist, deep health checks, live verification, report format.

## Requirements

- `python3` (stdlib) for `scripts/rollout_planner.py`, `scripts/kill_switch_audit.py`, `scripts/flag_debt_scanner.py`, `scripts/compatibility_checker.py`, `scripts/rollback_generator.py`; `bash` and `curl` for `scripts/verify_live.sh`; `git` for tags and flag ages. Run each with `--help`.
- The target platform's own deploy CLI, authenticated by the user. A flag service is optional: a config file in the repository or a self-hosted open-source service is enough.
