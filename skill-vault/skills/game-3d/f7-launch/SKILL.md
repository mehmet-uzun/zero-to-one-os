---
name: f7-launch
description: "Phase F7 launch and first distribution: launch plan and channel rules, organic content and calendar, channel drafts, first distribution order per branch, community, review loop, approved publishing (G1), paid items (AA) and the K7 traction gate. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# F7 Launch and first distribution

Run the launch from the packages K6 approved: plan the channels, draft content, publish only approved packages through a person or an approved scheduler draft, start the review loop and measure the first wave. Launch differs by branch: C aims at the first 1,000 downloads, B moves design partners to first paying customers with one announcement wave, T aims at the first active connections in directories.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- The current phase is F7 (K6 `gec`), or a Mode B re-entry chose F7 for a relaunch.

## When not to use

- K6 is not `gec`: there is nothing approved to publish.
- Paid acquisition at scale: F8 (branch C opens paid only after K7).
- Posting, replying or uploading as the agent: every publication goes through G1 and a person or a scheduler draft from an approved package.

## Inputs and reading

- Playbook: `{plugin_root}/docs/playbook/13-f7-lansman.md`: "Ortak kurallar" and branch summary, then 13.1 organic content (C), 13.2 channel rules table, 13.3 first distribution order (your branch only), 13.4 founder-led content, 13.5 community channels, 13.6 review and reputation, 13.7 Mode B note, 13.8 K7.
- Gate criteria: `.appbuilder/gates/K7.yaml`. K7 depends on K5.event (Ek H); without a visible activation event the traction criteria are not assessed.
- F6 packages (creative bank, ASO pack, listing pack, lifecycle), `F2/gtm.md`, `F1/karar.md` (Mode B relaunch target).

## Steps

1. Get the step list: `python3 "{plugin_root}/scripts/catalog.py" steps --faz F7 --dal <X> --rigor <R> --json` and follow it in order.
2. Launch plan (F7.1): one row per channel with time, responsible person, approved package id and fallback plan. Channel rules from 13.2 are hard limits: no vote or upvote requests, personal accounts where the platform requires them, no agent posting to community platforms, a Show HN only with a demo that works without sign-up or a public repo.
3. Content (F7.2, F7.3): drafts per branch (C short video and slideshow system, B proof content, T developer content and changelog); the calendar comes from `templates/icerik-takvimi.md` and names the hook and first-frame variant for every repeat. Every draft passes the voice check and the claim check before it enters a package; AI labels from the F6 creative bank stay on.
4. Channel drafts (F7.4) and first distribution plan (F7.5): only drafts and order. Branch C order: account warm-up and hook bank, founder video and slideshow, a few community and directory posts for feedback, paid micro creators only from the `ad_spend` bucket with always ask, paid ads only after K7. Branch B: design partner activation, first contract and invoice, announcement wave, marketplace thresholds before applications. Branch T: install and first successful tool call per directory, then announcement, then quality re-measurement.
5. Community (F7.6): open a channel only past its threshold (an empty server is a negative signal); write the moderation rules.
6. Reviews (F7.7a public, F7.7b export) use the `review-collector` method: theme tags, reply drafts (Play replies at most 350 characters), crisis trigger check. Replies are entered by a person after approval (F7.10).
7. Execution, per approved package: `state.py record-approval <app>/state.json F7.9 --gate G1 --packet <package> --quote-file <file holding user sentence>`, then the `publish_handoff` slot creates a scheduler draft or a handoff file; the person publishes; F7.11 checks read-only (post live, platform label right, first 72 hours). Store-related submissions use the `store-submission-pack` method.
8. Paid items (F7.12): micro creator payments and any ads are `ad_spend`, always ask, within the weekly limit in `state.budget.ad_spend`; the person pays, the main session records with `record-human-step --approval`.
9. Gate (F7.8): the `report_writing` slot fills `templates/faz-raporu.md` into the launch report; the director writes `gates/K7-{date}.md`. K7 reads only rows that exist in the Monday table (F9 starts on launch day). Stop for the human decision.

## Branch differences

- C: K7 reads 1,000 downloads, RPD measured in the same window, one content piece that held (views or save rate threshold in the gate file).
- B: at least one paying customer from the first design partners; activation rate measured with the product definition. Product Hunt is required, press comes after proven organic.
- T: at least one directory application and weekly active connections measured; directory approval itself is not a gate criterion.
- Mode B relaunch: never shut the old version overnight; new interface as opt-in beta and staged rollout; announcement order in-app, email or push, release note, social, every text through G1; K7.C reads the relaunch acquisition target from `F1/karar.md`.

## Verification

- `state.py progress` shows F7 steps done; each `F7/yayin-kaydi-{packet}.md` has a matching `approvals[]` record and a verification (`state.py audit` reports 0 unapproved executions).
- `F7/icerik-takvimi.md` and the launch report have no `[...]` placeholder; the review loop file exists for at least one week.

## Pitfalls

- Treating a scheduler draft as publication, or publishing from a draft that is not the approved package (the package sha256 is checked by `audit`).
- Asking for upvotes in launch copy, or posting from the agent to community platforms.
- Reading K7 from numbers that are not in the Monday table.
- Starting paid ads in branch C before K7.
