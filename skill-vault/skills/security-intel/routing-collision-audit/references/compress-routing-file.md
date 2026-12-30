# Compressing a routing file into functional areas

Use only when the scan reports a routing file over the size threshold. The pattern replaces one row per skill with one entry per functional area. Each entry lists the skills it can dispatch to in a `(dispatcher for: ...)` clause. The model reads one area entry and then the area skill, which holds the detailed routing. Measured in the source project: the dispatcher form at roughly half the size matched or beat the one-row-per-skill form, while a version that dropped the dispatcher clause collapsed badly. The clause is the routing signal.

## Preconditions (refuse if either fails; only an explicit user override bypasses them)

- The routing file is at least 12 KB. Below that, compression overhead exceeds the benefit.
- `git status` shows no uncommitted change to that file, so the edit does not tangle with the user's own work.

If two routing files exist, compress the larger first. If only the small one is bloated, compress that one.

## Entry format

```text
- **{Area name}**: {comma-separated trigger phrases} -> `{area skill}`
  (dispatcher for: {comma-separated sub-skill names})
```

Rules:

- 12 to 15 areas is the sweet spot. Fewer than 5 makes each area too broad; one area per skill defeats the purpose.
- Trigger phrases are broad enough to catch the intent.
- The sub-skill list is complete. It is how the model learns what is available. A forgotten sub-skill is unreachable.
- Always-on gates and checks (acknowledge, safety gates, entity detection) stay as separate single rows. They run on every message and are not dispatched.
- The area skill has its own internal routing table.
- Do not turn the file into a table of area names only (a resolver of resolvers); the model then picks area names instead of drilling into sub-skills.
- Keep file system paths and personal identifiers out of the compressed text.

## Procedure

1. Check both preconditions.
2. Group skills by domain into areas; list each area's sub-skills.
3. Write the entries; keep the always-on rows.
4. Show the diff and wait for explicit approval before staging.
5. **Mandatory verification before committing**: run routing-eval against the compressed routing context. Top-3 accuracy must stay at or above the gate (90 percent in this repo) and no previously passing fixture may fail. If it drops, revert and tune: a sub-skill missing from a dispatcher list, trigger phrases too narrow, or areas collapsed too aggressively. Do not commit on a failing check.

## Maintenance

New skill: add it to its area's dispatcher list, update the area skill's routing detail, re-run routing-eval. New area: create the area skill with its internal routing, add the entry, re-run routing-eval.
