---
description: "Tech debt map of a repository: scan with marker age, hotspots and ranking from the tech-debt-inventory method, dated snapshot kept outside the repo, trend against the last run, payment plan for this week, this month and the backlog"
argument-hint: "[directory, default: current]"
disable-model-invocation: true
---

# Debt map

Find, rank and track the technical debt of one repository, and say which debt to pay now and which can wait. Not all debt is bad: some is strategic. The job is to make the invisible visible so the decision is deliberate.

Scope: `$ARGUMENTS` (empty: the current repository). Generated, vendored and dependency folders are excluded by the scanner.

## Locate the scripts

- The method: `tech-debt-inventory` in the z2o-os library. Find its folder like this (stop at the first hit): paths the router listed this session; `*/library/*/tech-debt-inventory/SKILL.md` under `${CLAUDE_PLUGIN_ROOT}/../z2o-os`; `library/*/tech-debt-inventory/SKILL.md` under `${CLAUDE_PLUGIN_ROOT}/../z2o-os`; `**/library/*/tech-debt-inventory/SKILL.md` under `~/.claude/plugins`. Read its SKILL.md; below, `<method>` is that folder.
- Snapshot place: `${CLAUDE_PLUGIN_ROOT}/scripts/debt-map/debt_state.py`. Write full paths in every call.

## Rules

- The repository stays untouched: inventories and priorities go to the snapshot directory under `paths.state_dir`, never into the repo (and never into `.claude/`, a protected path).
- Every figure traces to a script output. A tool that is not available is "skipped", not a made-up score.
- Output language is the profile `locale.lang` (`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/_am_profile.py" --get locale.lang --raw`); dates are shown in `locale.date_format`, file names stay ISO.

## Steps

1. **Snapshot place.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/debt-map/debt_state.py" <repo> --create --json`. Exit 3 (isolated): no snapshot is kept; write both outputs to a temporary file under `$TMPDIR` instead, keep the result in the conversation, skip step 5.
2. **Scan.** `python3 <method>/scripts/debt_scanner.py <repo> --marker-age --output <inventory>` (`<inventory>` from step 1). Report the summary counts and `summary.marker_age` (oldest marker, how many older than 30 days; `no-git` means no history, say so).
3. **Add what the scanner cannot see**, read-only: outdated or deprecated dependencies from the manifests, hardcoded URLs, ports or credentials (names only), empty or commented-out tests, `@deprecated` use. Each as an item with evidence, as the method's step 2 says.
4. **Rank.** `python3 <method>/scripts/debt_prioritizer.py <inventory> --output <priorities>`. Adjust a score only when you know it is wrong, and say that you did.
5. **Trend.** When `previous` from step 1 is not empty: `python3 <method>/scripts/debt_dashboard.py <previous files> <inventory> --format text`. Name what is new, what was resolved and the direction.
6. **Report.**

   ```markdown
   # Tech debt map: <project>
   **Date:** <date>  **Files scanned:** <n>  **Debt items:** <n>

   ## Summary
   - Critical: <n>  High: <n>  Medium: <n>  Low: <n>

   ## Hotspots
   | File | Items | Complexity | Changes (window) | Priority |

   ## Inventory
   ### Critical
   1. **<file:line>**: <description> (impact <n>, effort <hours>) -> <method that handles it>

   ## Payment plan
   ### This week
   - [ ] <quick wins and critical items from payment_plan.this_week>
   ### This month
   - [ ] <payment_plan.this_month>
   ### Backlog
   - [ ] <payment_plan.backlog>

   ## Metrics to track
   - Debt markers: <n> (oldest: <file:line>, <date>)
   - Health index: <n> (trend: <direction>)
   ```

   End with the first three items to fix and where the snapshot was saved. Suggest running it again in a month.

## When not to use

- Carrying out the refactor: `z2o-os:safe-refactor`. Dead code removal: the dead code cleaner method.
