---
name: tech-debt-inventory
description: "Build, prioritize and track a codebase tech debt inventory: scan, hotspots (churn x complexity), debt markers, WSJF ranking, trend and post-cleanup check. Teknik borç envanteri, borç haritası, önce neyi refactor edelim."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

Scan a codebase for technical debt, rank it with git-based hotspots, track it in dated snapshots, and prove that a cleanup actually reduced it.

## When to use
- Tech debt map, "what should we refactor first", cleanup sprint planning, taking over a repo, monthly code health review.
- Before editing a risky file (code health gate below).
- After a cleanup, to show the targeted counts dropped.

## When not to use
- Deleting dead code: use the dead code cleaner method.
- Carrying out a refactor: use safe-refactor. Design-level simplification of a module: use `module-interface-design`.
- Auditing a whole UI for WCAG conformance: use the accessibility audit method; this skill only tracks what was deferred.
- Performance problems: measure first with a profiler, not an inventory.

## Requirements
- `python3` (stdlib only) and `git` for hotspots (the scanner still runs without a repository).
- Optional: a coverage report (coverage.py `coverage json`, or a `{path: percent}` JSON file), a language complexity tool, a code health MCP server. None is required; if a measuring tool is unavailable say "skipped" and never invent a score.

## Steps
1. Scan. All paths relative to this skill folder.
   ```bash
   python3 scripts/debt_scanner.py <repo> --output debt_$(date +%F).json
   python3 scripts/debt_scanner.py <repo> --format text          # quick read
   ```
   Options: `--days 90` hotspot window, `--coverage coverage.json`, `--no-git`, `--include-tests`, `--max-function-lines`, `--complexity-warn`, `--complexity-crit`, `--marker-age` (author date of every TODO, FIXME, HACK, XXX and `debt:` line from `git blame`; at most `--marker-age-max 200`, the rest get `age_reason: limit`; no repository gives `age_days: null` with `age_reason: no-git`). Report `summary` counts to the user, and `summary.marker_age.oldest` when present. Check exit code (2 = bad directory).
2. Add what the scanner cannot see: test debt (coverage gaps on critical paths, flaky tests), dependency debt (`npm audit`, `pip-audit`, outdated majors), documentation and infrastructure debt (see [taxonomy](references/taxonomy.md)). Put each as an item with evidence and a class.
3. Harvest `debt:` markers (`markers` in the inventory; grep recipe in [prioritization](references/prioritization.md)). Items with no upgrade trigger are tagged `no-trigger`.
4. Prioritize.
   ```bash
   python3 scripts/debt_prioritizer.py debt_2026-01-01.json --framework wsjf --capacity-hours 80 --debt-share 0.2 --output priorities.json
   ```
   Frameworks: `cost_of_delay` (default), `wsjf`, `rice`. The output has `prioritized_backlog`, `by_file`, `sprint_plan`. Scores ease, impact and risk (1-5) come from a lookup table; adjust any that you know are wrong and say that you did.
5. Deliver the list: top items with ease, impact, risk, effort and which method handles each (`safe-refactor`, dead code cleaner, `module-interface-design`, manual). Use the summary table and remediation plan template in [prioritization](references/prioritization.md). Close with the payment plan from `payment_plan` in the prioritizer output (the rule is fixed so two runs compare):

   ```markdown
   ## Payment plan
   ### This week (quick wins and critical items)
   - [ ] <file:line> <what to do> (<hours> h, <method>)
   ### This month (impact 4 or more, more than 4 hours)
   - [ ] <file or module> <refactor> (<hours> h, <method>)
   ### Backlog
   - [ ] <items to plan later>
   Oldest marker: <file:line>, <date>, <days> days (or "no git history")
   ```
6. Track. Keep dated snapshots (`debt_YYYY-MM-DD.json`) and run
   ```bash
   python3 scripts/debt_dashboard.py snapshots/*.json --format text
   ```
   It reports totals, points per kloc, health index, new versus resolved items, and the trend direction.
7. Verify a cleanup: rescan, then
   ```bash
   python3 scripts/debt_dashboard.py snapshots/*.json --expect-drop high_complexity,duplicate_code
   ```
   Exit 1 means a targeted type did not drop. A cleanup that does not move these counts is rework, not paydown.

## Design and accessibility debt lane
Deferred Minor and Note findings from design critique or accessibility review go into a separate register with a mandatory "who is affected" field, escalation rules and explicit user acceptance for accessibility items. Capture after each review, review before planning. Details: [references/design-debt.md](references/design-debt.md). Critical and Major findings are fixed, not registered.

## Code health gate (before editing a risky file)
1. Baseline: complexity (cyclomatic primary, cognitive secondary) and hotspot rank of the file, or a code health tool's score if the project has one.
2. Scope by baseline: severe debt (very high complexity, red score) means a minimal diff only; moderate means no drive-by refactors; healthy means refactoring is safe but still verified.
3. After the change: measure again with the same tool. If the number got worse, the task is not done.
4. If no measuring tool is available, write "skipped" and rely on tests and lint; do not make up a score.

## Verification
- Scanner exit code 0 and an inventory file with `debt_items`, `summary`, `hotspots` (or an explicit note why hotspots were skipped).
- The hotspot formula line is in the report, including whether coverage was used.
- After a cleanup: dashboard `--expect-drop` for the targeted types exits 0 and the new snapshot is stored.
- Any figure in the report can be traced to a script output or a command you ran.

## Pitfalls
- Analysis paralysis: set a time box, rank with good-enough scores, then fix.
- Chasing zero debt: manage it. Debt in code nobody changes is low priority.
- Ranking by ugliness instead of change frequency: hotspots first.
- Comparing health index across different configs or tools: it is a trend number for one config only.
- Invented money figures. Use hours from the effort table or from your own data.
- Counting a simple switch with returns as critical complexity.
- Scanning generated, vendored or migration code (excluded by default; keep it excluded).

## References
- [references/taxonomy.md](references/taxonomy.md): classes, thresholds, severity, status lifecycle.
- [references/prioritization.md](references/prioritization.md): per-item scores, frameworks, hotspot formula, debt markers, sprint allocation, remediation template, strategies, prevention.
- [references/design-debt.md](references/design-debt.md): design and accessibility debt register, escalation, acceptance.
- [references/communication.md](references/communication.md): reporting by audience.
