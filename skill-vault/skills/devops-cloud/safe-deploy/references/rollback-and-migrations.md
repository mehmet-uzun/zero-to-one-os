# Rollback, forward fix and safe migrations

## Rollback or forward fix

| Severity | Data impact | Time to fix forward | Decision |
|---|---|---|---|
| Critical (outage, corruption) | any | any | roll back now |
| High (key flow broken) | none or minor | > 30-60 min | roll back |
| Medium (degraded, workaround exists) | none | > 2 h | consider roll back; otherwise fix forward |
| Low (cosmetic, rare) | none | any | fix forward |
| any | schema or data already changed in a way old code cannot read | - | fix forward; restore from the restore point only if data itself is wrong |

Principles: speed over perfection (roll back first, debug later); one rollback, not a chain of hurried changes; communicate what happened; postmortem once stable. A database rollback can lose data written since the change; prefer a forward fix when migrations have run.

## Rollback commands by platform

| Platform | Rollback |
|---|---|
| Kubernetes Deployment | `kubectl rollout undo deployment/<name>` (optionally `--to-revision=N`), then `kubectl rollout status` |
| Container service / swarm | redeploy the previous image tag or `docker service update --rollback <svc>` |
| Blue-green | switch the selector or target group back to the previous color |
| Canary | route 0% to canary, scale it down |
| Feature flag | set the flag to 0% |
| VM with releases directory | point the `current` symlink at the previous release, restart the service |
| Static or managed hosting | redeploy the previous tag or use the host's per-deploy history |
| Infrastructure as code | apply the previous reviewed plan; see the infra-as-code method |

Every deploy report includes the exact rollback command for that deploy.

## Migrations that keep rollback possible

Run migrations separately from the app deploy: migrate first (expand), deploy second. The old version must keep working against the new schema for at least one release cycle.

Expand-contract across releases:
```
Release N    expand:   add the new column/table (nullable or with a default); create indexes without long locks
Release N+1  migrate:  deploy code that writes both old and new, backfill in batches, then read from new
Release N+2  contract: drop the old column only after no running version references it
```

Rules:
- Additive changes only within a release; destructive steps (DROP, NOT NULL on existing data, type changes, renames) wait for the contract release.
- Keep a versioned undo script next to each forward migration (e.g. `V20261005__add_currency.sql` with `V20261005__add_currency.undo.sql`), and test the undo in staging before the forward runs in production.
- Prove compatibility by running the old application version against the new schema in staging.
- Create indexes without blocking writes where the database supports it (e.g. a concurrent index build) and run large backfills in batches.
- Take and restore-test a backup or snapshot before any destructive step; record it as the phase's restore point.

Gate before approval:
```bash
python3 scripts/compatibility_checker.py --before schema_before.json --after schema_after.json --type database
python3 scripts/compatibility_checker.py --before openapi_old.json --after openapi_new.json --type api
python3 scripts/rollback_generator.py --input plan.json --output rollback-runbook.md
```
The change is approved only when the checker exits 0 (or every breaking item is accepted in writing by the owner via `--accepted`), and the rollback generator exits 0 (every phase has a rollback and a verify command, destructive steps have a restore point). Re-run both after any schema revision. The schema migration method covers writing the migrations themselves.

## Service cutovers

- **Strangler fig**: put a routing layer in front of the old system, move one route or capability at a time to the new system, monitor error rate and latency per route, retire old parts once the new ones are stable.
- **Parallel run**: send production requests to both old and new, serve the old response, compare outputs offline; cut over by percentage once mismatches are understood. Non-idempotent operations must not execute twice (shadow traffic is read-only or uses a sandbox).
- **Data reconciliation**: compare row counts, checksums of critical columns, and business aggregates (sums, counts) between source and target; look for rows missing on either side; repair with idempotent scripts and log every correction.

## Validation checklists

Pre-change:
- [ ] plan reviewed and approved; owner and on-call named
- [ ] rollback procedure tested in staging
- [ ] monitoring and alerts in place for the affected paths
- [ ] backups verified (restore tested, not just scheduled)
- [ ] performance baseline recorded

During:
- [ ] phases executed in order with their verify commands
- [ ] metrics watched continuously; deviations written down with time
- [ ] rollback executed as soon as a trigger fires

After:
- [ ] success criteria met; reconciliation passed
- [ ] watched for the agreed window (72 hours for large migrations)
- [ ] runbooks and docs updated; legacy decommissioned only when no longer needed
