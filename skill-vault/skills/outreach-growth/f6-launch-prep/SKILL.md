---
name: f6-launch-prep
description: "Phase F6 launch preparation: store listing and ASO pack, web and GEO pages, tool listing pack, compliance checklist, lifecycle and support setup, creative bank, measurement readiness, localization, K6 gate and the G1 store submission pack. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# F6 Launch preparation

Turn a built product (K5 passed) into ready-to-submit packages for every surface where it will be found, plus the compliance, lifecycle, support, measurement and localization groundwork the launch needs. F6 produces packages only: submission, deploy and data connections happen after K6 in their own execution sub-workflows, each behind its own approval.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- The app's current phase is F6 (`state.py next` says so) or a Mode B re-entry chose F6.
- The entry skill hands you this file with the app folder, branch (`dal`), rigor and step id.

## When not to use

- K5 is not `gec` and this is not a Mode B re-entry: F6 has no inputs yet.
- Publishing or submitting anything: that is F7 (`publish_handoff`) or the F6 execution sub-workflows, always behind G1, G2 or G4.
- Changing prices or opening ad budgets: F8 and F9 (always ask).

## Inputs and reading

- Playbook: `{plugin_root}/docs/playbook/12-f6-lansman-hazirligi.md`. Read "Ortak kurallar", the branch summary table, then only the subsections your step needs: 12.1 store system (only when `product.surfaces` holds ios or android), 12.2 web, SEO and GEO, 12.3 tool listing (branch T, or B with integrations), 12.4 compliance checklist, 12.5 lifecycle, 12.6 creative bank, 12.7 measurement, 12.8 localization, 12.9 Mode B note, 12.10 K6.
- Cross sections: `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md` (18.2 store policies, 18.6 subscription law, 18.7 directory policies) for the compliance step.
- Gate criteria: `.appbuilder/gates/K6.yaml` (human copy `K6.md`). Criteria live only there; do not restate them in artifacts.
- Earlier artifacts listed in the catalog `girdi` of F6 (value proposition, GTM, product constitution, brand platform, name gate, PRD, accessibility matrix, event schema, security report, review themes in Mode B).

## Steps

1. Get the step list: `python3 "{plugin_root}/scripts/catalog.py" steps --faz F6 --dal <X> --rigor <R> --json`. Work only on the steps it returns, in order; the step `is` text, `slot`, `cikti` and `sablon` come from that output, never from this file.
2. Surface filter before each step. Store steps apply only when `product.surfaces` holds ios or android; the tool listing step (F6.5) applies to branch T and to branch B with integrations; a consumer app with a connector applies the tool listing rows as optional. Write "uygulanmaz" with the reason in the output file when a step does not apply; never leave it empty.
3. Store research is split by profile. F6.1a (`aso_audit`, profile A) reads only public store and web data and gets text, not file paths. F6.1b (`aso_metadata`, profile V) builds the keyword map and per-locale metadata from the app's own exports and the F6.1a file. Keyword sets are researched per market and language; a translated keyword set is not a keyword set.
4. Keyword map rules (branch C default): brand plus main keyword in the name; second cluster in the subtitle; remaining terms in the keyword field without repeating name or subtitle words; one keyword combination belongs to exactly one custom product page; mirror the clusters to custom store listings on Play.
5. Deterministic first (F6.2): character limits, repetition, forbidden phrases (ranking, price promotion, program attribution, health or certainty claims from `F2/anayasa.md`), competitor names. Record the check table in the ASO pack; persona and claim fit go to separate-context review.
6. Compliance (F6.6) runs the `store_compliance` slot and the `store-compliance` method: one row per U1-U15 item with status `yesil | kirmizi | uygulanmaz`, evidence link and check date. Every applicable row must be evidenced green for K6.
7. Lifecycle (F6.7): choose tools by stage and cost (record the monthly cost in the tooling bucket), write the deliverability checklist D1-D6 and set `eposta: evet` or `eposta: hayir` as a `key: value` line in `F6/lifecycle.md` (K6 reads it). Push prompt only after the aha screen; frequency and segments come from the `push-orchestration` method. Support minimum: help page, in-app support path, support address, written reply SLA.
8. Creative bank (F6.8) and store creative brief (F6.3): AI-generated realistic people or events carry a visible label column; paid image or video generation needs `budget.py status` first and stays a brief and prompt file when the budget or the gate says no.
9. Measurement readiness (F6.9): either read-only data connections are verified or manual export templates for every Monday table source are ready; the activation event must be visible in production (K5.event dependency).
10. Localization (F6.10): one file section per locale in `state.markets`; store metadata, in-app text, legal text; check every localized field against the same limits as step 5.
11. Gate (F6.11): the main session runs `gate.py package <app>/state.json K6`; the phase director completes `gates/K6-{date}.md` and writes the store submission pack from `templates/magaza-gonderim-paketi.md` using the `store-submission-pack` method. Stop for the human decision.
12. After `gec` only, the execution sub-workflows run one at a time, each starting with an approval package and `state.py record-approval`: store submission (G1, a person submits, F6.12), post-submission read-only check (F6.13), landing or site deploy (G2, F6.14), persistent read-only data connection (G4, F6.15). The agent never submits, deploys or connects.

## Branch differences

- C: all store tables apply; the ASO pack holds keyword map, per-locale metadata, custom product pages and deep links, screenshot and preview brief, in-app event calendar for the first three months, rating prompt moments and the deterministic check table.
- B: store work only with a mobile client, one to three custom product pages; the web set (comparison, alternative, integration, pricing, security pages) and review profiles are the primary discovery channel; DPA and security page rows in compliance.
- T: tool listing pack is mandatory (10-row checklist, one column per directory); docs site and agent-facing docs; a mobile listing opens only when the app has native value.
- Mode B: when F6 is the re-entry phase, apply the deterministic check to the live listing and write the fix list into the ASO pack; a rating reset is irreversible and goes into the G1 pack with an irreversible warning line.

## Verification

- `python3 "{plugin_root}/scripts/state.py" progress <app>/state.json` lists every returned F6 step as done, and no output file keeps a `[...]` placeholder.
- `python3 "{plugin_root}/scripts/gate.py" check <app>/state.json K6` exits 0, and the separate-context review filled every applicable K6 criterion.
- `F6/lifecycle.md` holds an `eposta:` line; `F6/uyum-checklist.md` has one row per U item with evidence.

## Pitfalls

- Submitting "just the metadata" from the agent: store submission is always a human action (`appbuilder.store_submission: human`).
- Reusing the same keyword combination in two custom product pages, or translating keywords instead of researching them per market.
- Treating unverified vendor observations (caption indexing, extra locale indexing) as decision rules; label them `dogrulanmadi`.
- Opening a data connection inside the preparation sub-workflow: connections are a G4 execution step after K6.
