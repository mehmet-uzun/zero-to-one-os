---
name: routing-collision-audit
description: "Static audit of the routing surface, not a quality review: colliding or duplicate skill/agent/command names, overlapping triggers, items missing from the index, bloated routing files. Çakışan skill adı, örtüşen tetik, görünmeyen bileşen."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Routing collision audit

Audit what the router and the model can see: which names collide, which triggers overlap, which components are invisible, which descriptions are too long, which routing files have bloated. The result is an evidence table and a keep-or-merge recommendation per colliding pair. Nothing is changed without approval.

This is a static catalog check. It does not judge whether a skill is good (use a review skill) and does not measure whether the router picks the right method (use routing-eval).

## When to use

- A new batch of skills, agents or commands was added or merged from several sources.
- The wrong skill keeps getting picked, or two skills seem to do the same job.
- A component exists on disk but the router never suggests it.
- The listing of registered skills looks truncated, or a routing file (CLAUDE.md, AGENTS.md, a rule table) has grown large.
- Deciding which components should be registered every session (DAILY) and which should stay searchable (LIBRARY).

## When not to use

- Judging the quality or correctness of a skill's content: use the relevant review skill.
- Measuring trigger accuracy against prompts: use routing-eval.
- Removing components. LIBRARY is not deletion; deletion is a separate, user-approved step.

## Requirements

`python3` (standard library only). Optional: `git` for the clean-tree check before a compression, `rg` for the evidence searches. No external service.

## Steps

1. **Scan.** From the skill's `scripts/` directory (set `S` to it):
   ```bash
   python3 $S/skill_collide.py --root plugins --index plugins/core/router/index.json --index-root plugins/core \
     --routing-file CLAUDE.md --routing-file AGENTS.md
   ```
   Add `--bundled <name>` (repeatable, names from the host's built-in command listing) to flag components that share a name with a built-in command or skill; such a pair competes for the same trigger, so either qualify the description with how it differs from the built-in or leave the component to the built-in. Add `--json` for machine-readable output, `--name-sim` and `--desc-jaccard` to tune thresholds, `--prefix` to override the short cluster prefixes that are stripped (`mkt-`, `eng-` and similar). Exit code 0 means no findings, 1 findings, 2 a usage or read error.
2. **Read the report in this order.**
   - Duplicate names: same normalized name after dropping a `plugin:` namespace and a cluster prefix (`postgres` and `postgres:postgres`, `mkt-copywriting` and `copywriting`). These blur routing the most.
   - Similar names and overlapping triggers: description Jaccard above the threshold. Open both files before deciding; a high score on boilerplate wording is a false positive.
   - Keywords claimed by several items: informational, but the phrase should have one owner. The other items either drop it or qualify it with their own object ("review a design" versus "review a diff").
   - Invisible: on disk but absent from the index, so the router and agents never see them. Also index entries whose file is gone.
   - Budget: registered descriptions over 200 characters, library descriptions over 300, empty descriptions.
   - Names equal to a host built-in (only with `--bundled`).
   - Routing files over 12 KB.
3. **Decide per colliding pair** and record it in an evidence table (format in [references/evidence-table.md](references/evidence-table.md)). Two buckets only: DAILY (registered) or LIBRARY (searchable). Every DAILY decision needs a concrete piece of evidence from the repo (file counts, config, history), not taste. The script's keep suggestion is a heuristic: a registered item beats a library one, then a verification section, then a stated "when not to use", then a narrower trigger. A tie means: merge the unique ideas into one and remove the other, by hand.
4. **Separate overlap fixes by type.**
   - Same job: keep one, move its unique ideas in, retire the other.
   - Same phrase, different objects: keep both, qualify the phrase in each trigger.
   - Registered but rarely needed: demote to LIBRARY (the router still suggests it).
5. **Routing file bloat.** If a routing file is over the threshold, consider compressing it into functional-area dispatchers. Preconditions, entry format, the do-not list and the mandatory regression check are in [references/compress-routing-file.md](references/compress-routing-file.md).
6. **Settings or manifest changes** (hiding a skill from the listing, editing a table the user also edits): follow [references/safe-config-change.md](references/safe-config-change.md): show the exact change list first, get approval, write a verified backup, give a restore command. Fences for managed content live there too.
7. **Verify.** Re-run the scan after any applied change: the findings you fixed are gone and nothing new appeared. Rebuild the router index, then run routing-eval to confirm accuracy did not regress. Return a compact report: counts of DAILY and LIBRARY, collisions found and resolved, stale surfaces removed, open questions.

## Verification

- `python3 tests/test_skill_collide.py` passes (run from this skill's directory).
- After a fix: the scan reports no duplicate names, the index lists every item on disk, and routing-eval's top-3 gate still passes.
- Every DAILY or "keep" decision cites evidence; no decision rests on preference alone.
- No file outside the agreed change list was modified, and a backup exists for any edited settings.

## Pitfalls

- Treating the Jaccard score as a verdict. Shared boilerplate ("use when", "TR:") inflates it; read both descriptions.
- Deleting instead of demoting. A LIBRARY item stays reachable through search.
- Fixing the symptom in the index while the duplicate stays on disk. The index is generated; fix the source file.
- Listing every skill's body in a router skill. A router lists names and triggers only.
- A skill that exists on disk but is not in the index or manifest is invisible to agents. Keep the registration step in the checklist whenever a skill is added or removed.
- Applying a compression to a dirty working tree or without a diff review.

## References

- [references/evidence-table.md](references/evidence-table.md): table format, review passes by type, final report.
- [references/compress-routing-file.md](references/compress-routing-file.md): functional-area compression.
- [references/safe-config-change.md](references/safe-config-change.md): backup, restore, managed blocks.
- Support: `scripts/skill_collide.py`, `tests/test_skill_collide.py`.
