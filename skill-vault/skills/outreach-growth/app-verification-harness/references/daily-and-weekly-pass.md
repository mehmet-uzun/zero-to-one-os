# Daily delta pass and weekly full pass

A feature map rots the moment the app changes. The weekly pass proves every feature live. A daily pass cannot, so it answers a narrower question: did anything that merged since the last pass change what a user sees, and does the rest still hold where it is cheapest to look? This is a procedure, not a scheduler: do not create automations, merge or post externally unless asked.

## Inputs

- `BASE`: the `Maintenance baseline` line of the map index, the previous completed pass's target. `TARGET`: the frozen full SHA of the main branch now. Deepen a shallow clone until BASE is present; an empty log from a shallow clone is not "no changes".
- Date-derived rotation (no stored state): with `d` the UTC day of the year and `n` families per day (about a seventh of the map), today's families are those at positions `(d mod 7) * n` to `(d mod 7) * n + n - 1` of the index table in ID order.
- Optionally yesterday's ledger, for `evidence_ledger.py report --baseline`.
- Record the UTC time, model and spend budget, accounts and keys available, permitted side effects.

## Tiers, cheapest first; stop when the budget runs out

1. **Static, no stack.** Map check (Source paths exist, IDs unique), coverage of unmapped routes, test ids the map drives that no literal in the source accounts for. A new unresolved id is a rename until a drive says otherwise.
2. **Changed, the core.** `map_affected.py` from BASE to TARGET. Drive every sub-feature of each listed family on each entry point, desktop and phone for UI changes. Widen shared paths (components, styles, API clients, hooks, stores, schemas, dependency bumps) to their consumers. Unmapped source paths are map gaps. Also re-drive every row whose gotcha links an issue that closed since BASE.
3. **Smoke, every family.** First entry point, an application-error sweep, and the one recipe that proves the page's main state; one ledger row per family.
4. **Rotation.** Full recipes for today's slice, so every family gets full depth weekly. Model-backed steps run only inside the budget; without a key they are blocked.

An unfinished tier 2 never moves the baseline. When tier 2 shows most of the map is affected, run the full procedure instead.

## Reading the result

Render the report with the baseline ledger. Fail and blocked rows first; the "Changes since baseline" section is the verdict.

- Newly failing on a family driven for a changed path: an introduced-in-range candidate. Re-drive the same minimal recipe on BASE (a second launch on a separate worktree at BASE) before calling it a regression. Claim introduced-in-range only when BASE passes and TARGET fails under comparable conditions (browser, viewport, fixtures, backend versions); otherwise classify as reproduced-on-both, environment or harness gap, intent gap, or origin-unconfirmed.
- Newly failing elsewhere, or newly passing without an explaining change: an undocumented change; cite the commit and ask.
- "Not checked this run" rows are the rotation moving on, not regressions.

## PR-intent ledger (weekly)

Resolve every commit in BASE..TARGET to its change request through the hosting API, not commit-message regexes. Read description, linked issue criteria, review discussion and file list.

| Commit / change | Changed paths | Feature IDs and entry points | Intended result (quoted) | Runtime proof needed |
|---|---|---|---|---|

Keep intent (documented, undocumented, contradictory) independent of runtime (pass, fail, blocked, not-run): a working change can still be undocumented. Unresolvable changes are unknown intent. Never edit a change description to justify behavior after the fact.

## Weekly source wave and live pass

One read-only reader per feature file reads current source and returns: summary, entry points, likely drift with citations, new surfaces missing from the map, one live recipe. Readers never edit or drive the browser. Re-check stale claims when the CLI gained verbs: grep the map for `blocked`, `not run`, `harness gap`, `cannot be driven`. Then one coordinator drives every feature at least once and every changed behavior on all its entry points. Invariants: never drive an instance not doctored since its last surprise; evidence survives every cleanup; nothing a drive started outlives its usefulness.

## Outcomes and hand-off

- clean: everything covered, nothing to ship; no PR.
- changed: at most one change of proven map and CLI corrections, from the current main branch, carrying the moved baseline line and saying "delta" when it was a delta pass; never edit product code.
- blocked or partial: say exactly what and why; leave the baseline where it was.

Several agents: shard by whole family, each with its own launch, run variable and ledger; one coordinator merges the reports. A result that names no run, revision or entry point does not count.
