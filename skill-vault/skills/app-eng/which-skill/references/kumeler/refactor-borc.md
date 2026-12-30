# refactor-borc

Refactor, sadeleştirme, teknik borç envanteri

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `legacy-modernization` | workflow (registered) | Fan-out engine for legacy modernization: business-rule mining (rules), version deltas (deltas), migration batches (migrate), service scaffolding (scaffold), security scan (harden), portfolio sweep… | Workflow tool, name `z2o-os:legacy-modernization` or scriptPath `<core>/workflows/legacy-modernization.js` (Claude Code only; elsewhere read the script) |
| `safe-refactor` | skill (registered) | Execute a behavior-preserving refactor of specific code: decide if it is worth it, characterization tests for the code being refactored, extract/rename/move steps, split complex functions, typing… | registered skill `z2o-os:safe-refactor` (Skill tool), file `skills/safe-refactor/SKILL.md` |
| `ai-slop-sweep` | skill | Clean AI-generated changes on the branch diff only, before review, preserving behavior: narrative comments, phantom defensive checks, type laundering, swallowed errors, invented imports. Yapay zekâ… | read and follow `library/refactor-borc/ai-slop-sweep/SKILL.md` |
| `dead-code-cleaner` | agent | Repo-wide hunt for dead and bloated code, report first then safe deletion: unused exports, files and dependencies, unreachable branches, stale feature flags, single-impl abstractions, helpers… | read and follow `library/refactor-borc/dead-code-cleaner/SKILL.md` |
| `dependency-upgrade` | skill | Upgrade packages and frameworks in a working project by risk order: semver-gap inventory, security patches, majors one at a time, breaking-change catalog, rollback. Bağımlılık yükseltme, sürüm… | read and follow `library/refactor-borc/dependency-upgrade/SKILL.md` |
| `measured-optimization` | skill | Fix a known slowdown with a measured loop: baseline, one-hypothesis variants, correctness gate, negative control, before/after proof; also slow test suites. Performans iyileştirme, hızlandır… | read and follow `library/refactor-borc/measured-optimization/SKILL.md` |
| `tech-debt-inventory` | skill | Build, prioritize and track a codebase tech debt inventory: scan, hotspots (churn x complexity), TODO/FIXME harvest, WSJF ranking, trend and post-cleanup check. Teknik borç envanteri, borç haritası… | read and follow `library/refactor-borc/tech-debt-inventory/SKILL.md` |
| `debt-map` | command (registered) | /debt-map: tech debt map of a repository with marker age, hotspots and ranking (tech-debt-inventory), dated snapshot outside the repo, trend vs last run, payment plan this week, this month, backlog… | `/z2o-commands:debt-map` (user-invoked: suggest the command to the user) |
