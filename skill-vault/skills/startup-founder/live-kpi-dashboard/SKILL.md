---
name: live-kpi-dashboard
description: "Set up and run a self-refreshing KPI or metrics dashboard from live data sources: data contract, scheduled refresh tick, stale marking, notify only on meaningful change. Not a project status page. TR: canlı pano kur, KPI panosu, panoyu güncel tut, zamanlanmış yenileme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Live KPI dashboard

Turn a one-sentence request ("keep a dashboard of our order fulfilment, updated every weekday morning") into a persistent, self-refreshing page: a data contract first, every source verified with one live read, a JSON state file as the single source of truth, an HTML page derived from it, and a scheduled tick that keeps last good values when a read fails and speaks only when something material changed.

## When to use

- "Make a dashboard for <process> and keep it updated" from files, web pages, connectors, commands or a database summary table.
- Headline KPIs or metrics that must refresh on a schedule, with deltas, trends, targets and attention rules.
- One place to see the state of many items (orders, applications, shipments, tickets) gathered from several sources.
- A scheduled refresh tick fires for an existing dashboard, or the user asks to see or re-render one.

## When not to use

- A one-off status question: answer it directly.
- A project or task status page maintained by hand: a document or tracker, not this method.
- Service reliability (SLOs, burn-rate alerts, operator dashboards in a metrics stack): reliability-slo.
- An interactive exploratory chart without scheduled refresh: interactive-web-viz; a static figure: publication-figures; which chart form to use: chart-design.
- Watching a single price or availability threshold: a simple scheduled check is enough.

## Requirements

- `python3` 3.9+ (standard library only) for `scripts/dashboard.py`; run `python3 scripts/dashboard.py --help`.
- A scheduler: the agent platform's scheduled tasks, cron with the agent CLI in headless mode, or an in-session loop.
- At least one readable source: a local file, a web page, a connector or tool with read access, a command, or a database summary table. No paid service is required; a browser is optional for preview.

## Steps

### Setup (foreground, once)

1. **Static or live?** If the user did not say the page must refresh, ask one short question: "Should this refresh on a schedule, or is a one-time page enough?" A one-time page goes to interactive-web-viz.

2. **Define the contract.** From the request, pin down: the purpose in one line (the question the page answers), the level and audience (strategic, tactical, operational), the entities being tracked (rows, at the grain the user means), the fields per entity, 5-7 headline KPIs with a written formula each, the source of every field, what "needs attention" means, what change is material, and the refresh cadence. Ask about anything ambiguous: a dashboard at the wrong grain is worthless. Guidance: [references/kpi-design.md](references/kpi-design.md). Done when every field names its source.

3. **Create the files.**
   ```bash
   python3 <skill>/scripts/dashboard.py init dashboards/<slug> --slug <slug> --purpose "<one line>" --cadence "0 8 * * 1-5"
   ```
   Fill `dashboard.json` (KPIs, columns, entities, attention rules) and `provenance.json` (sources: kind, non-secret locator, `"access": "read-only"`) following [assets/example-dashboard.json](assets/example-dashboard.json) and [references/contract.md](references/contract.md). Mark columns that change every tick (such as "days open") `"material": false` and use an attention rule for them instead.

4. **Verify every source with one live read.** Read each source once now with the matching tool (file read, web fetch, connector read tool, command, summary query). Record what was actually retrievable; auth walls, missing permissions, empty results and rate limits surface here, not on the first unattended run. Drop or replace failing sources with the user, then set `verified_at` on each source. Never pick a tool that writes, sends or deletes as a source. Done when `python3 scripts/dashboard.py validate dashboards/<slug>` reports 0 errors and 0 warnings.

5. **Run the first tick and show the page.**
   ```bash
   python3 scripts/dashboard.py plan dashboards/<slug>            # keys to read, sources, readings shape
   # read each source, write readings.json with {"value": ...} or {"error": "..."} per key
   python3 scripts/dashboard.py tick dashboards/<slug> --readings readings.json
   ```
   The first population is always `[SILENT]`. Open `dashboards/<slug>/index.html` (or `dashboard.py serve`, bound to 127.0.0.1 with a per-process token) and show the user the page or its absolute path. Done when the page renders the live values and every value carries a retrieval time.

6. **Schedule the tick, with approval.** Only after step 5 succeeded. Present what will run, how often, where summaries go and how to stop it; schedule after a clear yes, using the platform's scheduled tasks, cron calling the agent CLI headlessly, or an in-session loop. The job prompt names the absolute path of `dashboard.json`. Choose a cadence that respects source rate limits. Details and prompt template: [references/safety-and-scheduling.md](references/safety-and-scheduling.md).

### Tick (each scheduled run)

7. **Plan and read.** `dashboard.py plan` lists every key with its source and the current tick. Re-read each source read-only. For each key write `{"value": <normalized scalar>}` or, if the read failed or the source changed shape, `{"error": "<short reason>"}`. Never write a guessed value, a zero for unknown, or a raw response. Include the full `entities` list when the source enumerates items.

8. **Apply.** `dashboard.py tick --readings readings.json` takes a lock, refuses readings planned against an older tick, diffs every field, keeps the last good value and marks it stale on a failed read, appends history and the change log, recomputes attention (rules, sigma baselines, repeated failures), writes the state atomically and regenerates `index.html`.

9. **Deliver only on material change.** If the last output line is `[SILENT]`, reply `[SILENT]` and send nothing. If it starts with `NOTIFY:`, send that line and the page path to the agreed destination. Delete the readings file if it held anything sensitive.

### Show on request

10. `dashboard.py render` then open `index.html`, or `serve` for a tokenized local URL; report the absolute path when no viewer is available.

## Verification

- `python3 scripts/dashboard.py validate <dir>`: 0 errors, 0 warnings; every KPI and column names a verified, read-only source.
- After setup: `index.html` exists, shows the live values, and every value in `dashboard.json` has `retrieved_at`.
- A failed read keeps the previous value with `"stale": true` and the page says "Stale since ... showing last good value"; after `stale_after_failures` failures it appears under "Needs attention".
- No-change ticks print `[SILENT]`; material ticks print `NOTIFY:` with what changed and what needs attention.
- `changes.jsonl` replays every change; `dashboard.json` and `index.html` agree after each tick.
- The schedule exists only after the user approved it, its prompt names the absolute state-file path, and the user knows how to stop it.
- Tool self-check: `python3 scripts/dashboard.py self-test` prints `self-test: PASS` (validation, silent and notify paths, stale handling, attention rules, entity changes, escaping, tick ordering, forbidden keys, tokenized local serve).

## Pitfalls

- Building the page before verifying sources: auth failures then surface on an unattended run.
- Overwriting last good values with an error page, an empty read or a zero.
- Treating `index.html` as the source of truth or editing it by hand.
- Notifying on every refresh; columns like "days open" or "last checked" marked material.
- More than 7 headline KPIs; KPIs without a written formula; vanity metrics nobody acts on.
- Tracking the wrong grain (per message instead of per application).
- Storing tokens, cookies, raw responses or headers in any dashboard file; putting a token into the page or its URL in a shared place.
- Using a write-capable tool as a source; heavy queries against production on every tick.
- Hardcoding home directories or relative paths in schedule prompts; scheduling without approval; no way to stop it.
- Status shown by red and green color alone.

## References

- [references/contract.md](references/contract.md): file roles, `dashboard.json` and `provenance.json` fields, value keys, readings file, materiality, attention rules, commands and exit codes.
- [references/kpi-design.md](references/kpi-design.md): levels and cadence, choosing 5-7 KPIs, user-perceived metrics, page hierarchy, conflicting numbers, summary tables, dynamic thresholds, layout.
- [references/safety-and-scheduling.md](references/safety-and-scheduling.md): what may be stored, read-only sources, escape-only rendering, local preview, scheduling options and prompt, delivery, stopping.
- [scripts/dashboard.py](scripts/dashboard.py): `init`, `validate`, `plan`, `tick`, `render`, `serve`, `self-test`.
- [assets/template.html](assets/template.html) (self-contained page, light and dark), [assets/example-dashboard.json](assets/example-dashboard.json) (valid contract and provenance).
