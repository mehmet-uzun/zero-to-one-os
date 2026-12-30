---
name: f9-measure
description: "Phase F9 measurement loop: weekly export check and Monday KPI table, single funnel drop, experiments and K9; monthly score series, 360 rescoring, portfolio decision and K9P; sunset plan and human-run sunset steps; closing report. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# F9 Measurement, learning and portfolio decision

F9 is a recurring loop. Every week: export check, Monday table, one funnel drop, experiment decisions, K9. Every first week of the month: score series, 360 rescoring, portfolio decision, K9P. When the decision is kill or pivot: the sunset plan and its human-run steps, then the closing report.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- The current phase is F9, or the Monday table must start on launch day (K7 reads it).
- A weekly (`{week}`), monthly (`{month}`) or sunset sub-workflow is due according to `state.py next`.

## When not to use

- Collecting data on a schedule or through an unapproved connection: v1 has no scheduled collection; the person exports, or triggers a read-only collection by hand after G0 and G4.
- Turning a flag on, killing a campaign or changing a price: a person does it (AA).
- Deleting data, removing listings or closing accounts as the agent: sunset steps are human steps behind G2.

## Inputs and reading

- Playbook: `{plugin_root}/docs/playbook/15-f9-olcum-portfoy.md`: common rules O1-O10 and branch summary, 15.1 Monday table, 15.2 single drop rule, 15.3 benchmark targets (your branch), 15.4 experiment loop, 15.5 weekly collection, 15.7 monthly portfolio decision, 15.8 sunset protocol, your branch section, 15.12 Mode B note. Data layer: `{plugin_root}/docs/playbook/17-veri-katmani.md` (17.5 metric dictionary, 17.6 collection and validation).
- Gate criteria: `.appbuilder/gates/K9.yaml` (weekly), `.appbuilder/gates/K9P.yaml` (monthly). Metric dictionary: `.appbuilder/metrics.yaml`.
- Week folder `F9/raw/{week}/` with exports and `MANIFEST.md`; `experiments.json` in the app folder.

## Steps

1. Get the step list: `python3 "{plugin_root}/scripts/catalog.py" steps --faz F9 --dal <X> --rigor <R> --json`. Weekly sub-workflows use `{week}` (ISO year-week), monthly ones `{month}`; progress counts only the current period's files.
2. Export check (F9.1): the person drops exports into `F9/raw/{week}/` and writes `MANIFEST.md`; the main session runs `python3 "{plugin_root}/scripts/metrics.py" manifest-check <app>/F9/raw/<YYYY-Www>`. Exit 1 means the table is still produced but every affected row is marked low confidence.
3. Reviews (F9.2) use the `review-collector` method; the 30 percent rule: if one tag explains more than 30 percent of 1-2 star reviews or support tickets, the step tied to that tag becomes the week's drop.
4. Monday table (F9.3) uses the `kpi-report` method and `templates/kpi-haftalik.md`: the main session runs `metrics.py compute --app <app> --week <YYYY-Www> --json`, values come only from exports or `degerler.csv`, never estimated; consistency pairs above 10 percent difference open a measurement fix item.
5. Single drop and experiment (F9.4): choose exactly one funnel drop for the week from the branch drop table; other drops go to the backlog. An experiment gets minimum sample and window before it opens. In `experiments.json` the agent may add items and write only `durum`, `kanit`, `analiz`; `karar`, `karar_veren`, `karar_tarihi` are written after a human decision.
6. Brand rows (F9.5): branded search and store branded search weekly; AI share of voice in the first week of the month.
7. K9 (F9.6): the director writes `gates/K9-{date}.md`; stop. After `gec`, the person applies flag or campaign changes (F9.Y1, AA approval first) and F9.7 records experiment states.
8. Monthly (F9.8, F9.9): 360 rescoring with the `audit-360` method; the K8 score series by month column, the decision matrix read top to bottom (first match wins: kill or pivot, rescue, maintenance, scale), kill switches and agent team metrics into `F9/portfoy-karari-{month}.md` with a `karar: <olcek | kurtar | bakim | pivot | oldur>` line (K9P reads it). The agent writes the recommendation and evidence; the decision is human.
9. K9P (F9.10): director package, human decision. In the first 12 months the real LTV/CAC row is `NOT_ASSESSED`.
10. Sunset (only after K9P with `oldur` or `pivot`): F9.11 uses the `sunset` method and `templates/sunset-plani.md`; F9.Y2 announcement (G1), F9.Y3 to F9.Y7 stop sales, renewals and refunds, data deletion, store and directory removal, domains and accounts (G2). Each is a human step with its own approval package and an irreversible warning line.
11. Closing (F9.12): `templates/post-mortem.md` into the sunset report; one lesson candidate through the `lesson_capture` slot (candidate only, rule promotion is a separate human decision).

## Decision rules

- One drop per week; fix nothing else that week.
- Targets are "upper half" targets with first-party peer data first; an unverified threshold is tracked, not a decision rule.
- Pivot opens a new app folder in Mode A from F0; the old app gets sunset or maintenance as a separate record.
- User data in exports never leaves `F9/raw/`; a cloud tool that would receive it needs the external data notice and the `user_data_out` gate.

## Verification

- `metrics.py manifest-check` result is quoted in the Monday table; `state.py progress` shows the current week's steps done and the previous week's files do not count.
- `gate.py check` for K9 or K9P exits 0 before the package is shown; `state.py audit` reports 0 unapproved executions after any sunset step.

## Pitfalls

- Filling a missing metric with an estimate; write "veri yok" and the reason.
- Fixing several drops at once, or running an experiment without a written minimum sample.
- Editing or deleting a hypothesis in `experiments.json`.
- Treating `karar: oldur` as permission to delete anything: every sunset step needs its own approval package and a person.
