---
name: kpi-report
description: "Weekly Monday KPI table from the metric dictionary: branch metric blocks, values only from exports, consistency pairs with the 10 percent rule, single funnel drop input, low-confidence labels. Uses metrics.py compute output. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# KPI report

Write the weekly Monday table for one app from `metrics.py compute` output and the week's exports, with a source for every number, the consistency check between overlapping sources and the inputs the single-drop choice needs. No value is estimated: a missing number is written as missing with its reason.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- F9.3: `F9/pazartesi-{week}.md` from `templates/kpi-haftalik.md`.
- F7 and K7: the table starts on launch day; K7 reads only rows present in it.

## When not to use

- Collecting data: the person exports (or triggers a read-only collection by hand after G0 and G4); this method only reads the week folder.
- Monthly portfolio series: the F9 monthly steps (F9.8, F9.9).
- Diagnosis scoring in F1-B: the `audit-360` method.

## Inputs

- `_slot` file written by the main session from `python3 "{plugin_root}/scripts/metrics.py" compute --app <app> --week <YYYY-Www> --json` (the lead has no Bash and never runs scripts), plus the `manifest-check` result for the same folder.
- `.appbuilder/metrics.yaml` (metric ids, formulas, sources, windows) and the week folder `F9/raw/{week}/` with `MANIFEST.md` and optional `degerler.csv`.
- Previous week's `F9/pazartesi-{week}.md` for deltas, `experiments.json`, `F9/yorum-haftalik-{week}.md`.
- Playbook: `{plugin_root}/docs/playbook/15-f9-olcum-portfoy.md` sections 15.1 to 15.5; `{plugin_root}/docs/playbook/17-veri-katmani.md` sections 17.5 and 17.6; `{plugin_root}/docs/playbook/ek-d-metrik-sozlugu.md`.

## Steps

1. Block selection: the branch block of the dictionary's Monday list (C, B or T); a hybrid app gets the B block plus the C block when a surface is mobile; always the common weekly rows. Keep the dictionary's order; never drop a required row.
2. Values: copy each value and its source from the compute output. A row the script marked "veri yok" stays "veri yok" with the script's reason. Do not compute a value the script did not compute, except a ratio whose two inputs are both present, written with the formula.
3. MANIFEST problems: if `manifest-check` exited 1, quote its problem lines under the table and mark every affected row `olcum guveni dusuk`.
4. Freshness: write the last data date per required source; older than 7 days is flagged (K9.tazelik).
5. Consistency pairs: for each overlapping pair (store trials against subscription backend, store proceeds against backend revenue on the same tax and commission base, installs against the install event; checkout subscriptions against the payment event; signups against the signup event; metered events against tool call counts) compute `abs(a - b) / max(a, b)` on the same window, with a time zone alignment line. Above 10 percent: open a measurement fix item (`tur: olcum` in `experiments.json` is written by the main session or the strategy lead) and label the row.
6. Deltas and drop input: week-over-week change per row; list the candidate drops from the branch drop table in the playbook, and the review 30 percent rule result if it fired. Do not choose the drop here; F9.4 chooses exactly one.
7. Targets: show the branch target column ("upper half" targets, first-party peer data first); an unverified target is shown with `dogrulanmadi` and is not used as a threshold.

## Verification

- Every required row of the branch block is present; every number has a source cell; "veri yok" rows carry a reason.
- The consistency table lists every applicable pair with its computed difference.
- No `[...]` placeholder left; the file name uses the current ISO week.

## Pitfalls

- Filling gaps with last week's value or an estimate.
- Comparing sources across different windows or time zones (store reports use Pacific time).
- Picking the week's drop in this file; that belongs to F9.4.
- Copying user-level rows from exports into the table; aggregates only.
