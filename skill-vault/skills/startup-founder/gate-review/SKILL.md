---
name: gate-review
description: "Shared app-builder method for every K gate: derive criteria, run deterministic checks, get a separate-context review, draft the gate package with the phase director, stop for the human decision and record it verbatim. TR: kapı incelemesi, kapı paketi, insan kararı."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Gate review

Bring one phase gate (K0, K1A, K1B, K2 to K8, K9, K9P) from derived criteria to a recorded human decision, without anyone but the human deciding.

## When to use

- A phase reaches its gate sub-workflow (`tur: kapi`): `state.py progress` shows `gate_ready`, or the user asks for the gate.
- A gate must be redone after `netlestir`, a re-entry, or an artifact changed after the decision (`sha_match` FAIL).
- The weekly K9 or monthly K9P cycle in F9.

## When not to use

- Execution approvals (G1, G2, G4, OP, AA): use the `human-step` method.
- A single criterion question without a gate decision: answer from the gate file, record nothing.
- Writing a gate decision the user did not give in this session: never.

## Steps

1. Get the gate sub-workflow and its package step: `python3 "{plugin_root}/scripts/catalog.py" steps --faz <F> --dal <X> --rigor <R> --mod <A|B> --dir <APP>/.appbuilder --json`; the step whose `tur` is `kapi` writes `gates/<K>-{date}.md` and its slot is `gate_package` (agent: the phase director). Read the gate file `<APP>/.appbuilder/gates/<K>.json` for criteria, `on_kosul_olcut` and `sonrasi`.
2. Criteria must be derived (normally at phase start): `python3 "{plugin_root}/scripts/gate.py" derive <APP>/state.json <K> --json`. Derive again only if the gate file changed (check or package exit 4); then the review below starts over.
3. Deterministic check: `gate.py check <APP>/state.json <K> --json`. Exit 1 lists FAIL criteria. Do not fix artifacts silently to turn a FAIL into a PASS during the gate; a fix is a rework step and is visible in the package.
4. Independent review: collect the criteria with `tip: ayri_baglam` and `applicable` not false. Spawn `z2o-startup-founder:appb-gate-reviewer` with: plugin root, app folder, the gate id and the gate file path, the criterion ids, and the evidence paths each criterion's `olcum.kaynak` points to. The reviewer must not be the context that produced the artifacts. Other review bindings of the `independent_review` slot (for example an z2o-os verifier agent) may run as support; the gate reviewer's block is the one recorded.
5. Save the reviewer block verbatim to `<APP>/<F>/_slot/<step>-independent_review.md`. Record each assessment in `state.json` `criteria[]` for that gate only: `evidence` = `{assessment, ref: <that _slot path>, date, by: "ajan", note}` and `passes` = true for PASS, false for FAIL, null otherwise. Touch no other field. Then `python3 "{plugin_root}/scripts/state.py" validate <APP>/state.json` must exit 0.
6. Budget line for the package: `python3 "{plugin_root}/scripts/budget.py" status <APP>/state.json --json` (exit 8 or 9 is reported in the package, not hidden).
7. Draft: `gate.py package <APP>/state.json <K> --json`. It writes `gates/<K>-{date}.md` from `templates/kapi-paketi.md` with the script-filled tables. Exit 2 "packet exists": a draft from earlier today exists; if the director has not written into it yet, use `--force`, otherwise keep it and continue with the director.
8. Director sections: spawn the phase director (`appb-product-director` for F0-F4, `appb-tech-director` for F5, `appb-growth-director` for F6-F9) with the packet path as output. It fills summary, CONCERNS and FAIL reasons, its recommendation (`gec`, `netlestir` with step ids, or `durdur`), cost and warnings. It changes no assessment, evidence reference or hash. Check: no `[...]` left in the director sections.
9. Present to the user in one message: packet path, counts per assessment, each FAIL and CONCERNS with reason, script and director recommendations, cost by bucket, proposed rework ids for `netlestir`, and for K9P the portfolio options. Ask: geç, netleştir (which steps) or durdur. STOP and wait.
10. Record only an explicit decision from the user's own message: `python3 "{plugin_root}/scripts/state.py" record-gate <APP>/state.json <K> --result gec|netlestir|durdur --quote-file <file holding the user's sentence, verbatim> [--rework <ids>] [--minutes <n>] [--portfolio <olcek|kurtar|bakim|pivot|oldur>] --json`. Ambiguous reply: ask once more; do not interpret.
11. After recording: `state.py progress <APP>/state.json --write`, then `state.py next <APP>/state.json --json`. On `netlestir`, go back to the listed steps (their old files no longer count). On `gec`, continue with the phase's execution sub-workflows (human-step method) and then the next phase.

## Verification

- `state.py get <APP>/state.json gates.<K>.approval_quote` equals the user's sentence; `gates.<K>.packet` exists; `gates.<K>.criteria_hash` equals `criteria_source.<K>.sha256`.
- `gate.py check` exit 0 or the FAIL criteria are named in the package with a reason.
- Every applicable `ayri_baglam` criterion has an evidence `ref` to the reviewer `_slot` file or an explicit `NOT_ASSESSED`.
- `state.py audit <APP>/state.json --json` reports 0 unapproved executions.

## Pitfalls

- Presenting the script recommendation or the reviewer's PASS as the decision. The human decides; record nothing without their sentence.
- Running `package --force` after the director wrote the sections: the text is lost.
- Assessing `ayri_baglam` criteria in the same context that produced the work: leave them `NOT_ASSESSED` instead.
- Retrying `record-gate` with a reworded quote after exit 4. Exit 4 means a missing derivation, a changed gate file or a stale packet; fix that.
- Editing an artifact after `gec`: the next `check` fails `sha_match` and the gate reopens.
- Draft phase gates (F3-F9) are not lighter: same criteria, same review, same human decision.
