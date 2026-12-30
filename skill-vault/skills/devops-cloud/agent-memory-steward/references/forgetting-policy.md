# Forgetting policy for an agent memory store

A store with no written forgetting rule only grows. Fill this in for each store the sweep covers, keep it next to the store's owner documentation (not inside the auto-loaded index), and lint the JSON block with `scripts/forgetting_policy_linter.py`. F1 and F4 are blocking: a store that fails either is not under control, however good its recall is.

**Store:** ________  **Owner:** ________  **Location:** ________  **Reviewed:** ________

## F1: explicit forgetting rule (blocking)

Choose at least one:

- [ ] **TTL:** entries expire or move to archive after ____ days without re-verification.
- [ ] **Capacity bound:** at most ____ entries / ____ index lines / ____ bytes. Eviction order: ____. The eviction order is the policy; "oldest first" is a decision, not a default, and the fact recalled once a year is often the one you cannot rebuild.
- [ ] **Relevance decay:** hot (used in the last 7 days) stays in the index, warm (8 to 30 days) at lower priority, cold (30+ days or never used) moves out of the auto-loaded index into topic files; frequent use resists decay, and recalling a cold entry reheats it.

Exempt from forgetting, and why: ________

For agent memory the mildest mechanism is usually enough: archive or supersede rather than delete. Mark a replaced fact `status: superseded` with `superseded_by: <entry>` so the history survives.

## F2: dedup at write time

- [ ] Before writing, search the store for the same topic and update the existing entry instead of adding a new one.

Duplicates let a stale copy outrank a corrected one.

## F3: consolidation

- [ ] A periodic pass merges small fragments on one topic into one entry. Cadence: ____
- [ ] A merge keeps the sources and dates of every merged entry.

Consolidation is lossy and amplifies errors: a wrong entry merged into a summary spreads past the point where its source can be traced.

## F4: contradictions (blocking)

- [ ] Contradictions are surfaced to a person with both versions, both dates and both sources.
- Who resolves them: ____  Where they surface: the sweep report.

Forbidden: `auto_merge`, `newest_wins`, `overwrite`, `last_write_wins`. Two entries that disagree may both have been true in different contexts: "deploys go through tool A" and "deploys go through tool B" is often a migration to record, not a conflict to pick a winner for.

## F5: scope

| | Who |
|---|---|
| Read | ____ |
| Write | ____ |

- [ ] Shared stores are read-only for agents that ingest untrusted content.

## F6: audit trail

- [ ] Every write carries a date and a source (session, file or person).
- [ ] Every sweep leaves one report listing each change; for stores git does not track, that report is the audit trail.

## F7: rollback and delete

- [ ] Earlier versions can be restored (git, or a dated backup taken before each sweep that writes).
- [ ] A single entry can be removed without editing others, and content can be redacted from history when an erasure obligation requires it.

## F8: growth-slope monitoring

- [ ] Each sweep records entries, index lines and bytes, and compares them with the previous sweep. Alert when the slope exceeds ____ per month.

## Lint this

```json
{
  "name": "<store name>",
  "forgetting": {"rule": "decay", "ttl_days": 180, "max_records": 400, "decay": "hot-warm-cold"},
  "dedup_on_write": true,
  "consolidation": {"enabled": true, "cadence": "monthly"},
  "contradiction_policy": "surface",
  "scope": {"read": ["<agents that read>"], "write": ["<who writes>"]},
  "audit_trail": {"timestamp": true, "source_attribution": true},
  "rollback": {"supported": true, "delete_path": "git or dated backup"},
  "growth_monitoring": {"tracks_slope": true, "baseline_only": false}
}
```

```bash
python3 "$SKILL_DIR/scripts/forgetting_policy_linter.py" --policy policy.json
# exit 0 PASS, 2 CONDITIONAL (controls missing), 4 FAIL (F1 or F4), 3 bad input
```

Prove a manual pass first: run one consolidation or decay pass by hand and check that it changed a decision before scheduling it.
