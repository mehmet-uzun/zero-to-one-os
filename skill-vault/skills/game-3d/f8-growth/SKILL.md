---
name: f8-growth
description: "Phase F8 growth engine: channel plan and unit economics, paid acquisition setup, creative matrix, referral, lifecycle flows, support, PR and community, B2B sales line, marketplaces, weekly performance loop and the K8 gate. People open budgets and publish. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# F8 Growth engine

Turn a product with proven organic retention into a measurable growth engine: paid acquisition, creative production, referral, lifecycle messaging, sales (B), marketplaces and partnerships (B, T), PR and community, support and customer success. F8 writes plans and packages; a person opens every budget, uploads every ad and publishes every flow.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- The current phase is F8, or an F8 lane opened by `start_after` (`state.py next` lists open lanes): C paid and referral after K7; B and T paid after K6; B sales line after K2; T directory applications from the start of F5.

## When not to use

- K5.event is not PASS: no paid budget opens and K8 is not assessed (Ek H).
- Price changes: they are F9 experiments, always ask.
- Writing to an ad account, CRM or lifecycle tool from the agent: never; exports and read-only access only.

## Inputs and reading

- Playbook: `{plugin_root}/docs/playbook/14-f8-buyume.md`: common rules O1-O10 and the branch summary, then the engine subsection your step needs (14.1 paid, 14.2 creative and fatigue, 14.3 referral, 14.4 lifecycle, 14.5 sales, 14.6 marketplace, 14.7 PR and community, 14.8 support), your branch section (14.9 C, 14.10 B, 14.11 T) and 14.12 Mode B note.
- Gate criteria: `.appbuilder/gates/K8.yaml`. Budget state: `python3 "{plugin_root}/scripts/budget.py" status <app>/state.json --json` (the main session runs it and passes the result).
- Earlier artifacts from the catalog `girdi` of F8, including the latest launch report and Monday table.

## Steps

1. Get the step list: `python3 "{plugin_root}/scripts/catalog.py" steps --faz F8 --dal <X> --rigor <R> --json`; follow `F8-plan`, then `F8-uretim`, then the execution steps per approved package, then the weekly `F8-dongu` and finally `F8-kapi`.
2. Channel plan (F8.1): unit economics model per branch (C: CPI, RPD, D60 and the estimated LTV method; B: NRR, GRR, payback; T: margin per action). Write `meta: evet` or `meta: hayir` as a `key: value` line in `F8/kanal-plani.md` (K8.C.event reads it). Read ad platform data only from exports or read-only tokens; run `paid_media_audit` read-only on existing accounts in Mode B.
3. Paid setup (F8.2) and creative matrix (F8.3): ladder and campaign structure as a plan; creative quota per week; every AI-generated creative gets the platform label check before any package. The plan names budget, account and rollback for each campaign so the always-ask package can be written from it.
4. Referral (F8.4), lifecycle flows (F8.5, using the `push-orchestration` method for push and in-app frequency caps and segments), support (F8.6), PR and community (F8.7), sales line (F8.8, branch B), marketplace plan (F8.9, branch B and T, using the `agent-distribution` method for agent-native directories). Re-check deliverability before any new email flow.
5. Production (F8.10): variants, lifecycle texts, outbound sequences, macros; every text passes the brand voice check and the claim check and goes into a G1 package. Product constitution claims (health, certainty, guarantee) stay forbidden.
6. Execution, one package at a time after `state.py record-approval`: F8.Y1 a person uploads ads and opens the budget (AA, `ad_spend` event in `state.budget.events[]` through `budget.py add`); F8.Y2 approved organic and PR publication through `publish_handoff`; F8.Y3 a person turns lifecycle flows live from the approved templates; F8.Y4 a person sends outbound (branch B).
7. Weekly loop (F8.11, F8.12): read performance from exports, flag fatigue and low performers, and write scale, stop or budget-change proposals to `gates/ad-spend-{week}.md` (72-hour rule, ladder step). A proposal is not a change: each budget change is a new AA package and a person acts.
8. Gate (F8.13): unit economics file and `gates/K8-{date}.md` by the phase director; stop for the human decision.

## Decision rules

- Agent flags signals; the human decides. An unverified threshold is tracked, never used as a decision rule.
- Every engine reports into the F9 Monday table; F8 keeps no separate KPI table.
- Web research agents and agents reading ad, CRM or user data never share a context; research crosses only as files.
- Spend stays inside the monthly cap and weekly limit of the `ad_spend` bucket; `budget.py` exit 8 is a one-line warning, exit 9 stops and asks.

## Branch differences

- C: Meta ladder, search ads tied to custom product pages, creators; K8 reads CPI under RPD, 50 optimized events per ad set per week (only when `meta: evet`), D60 RPD over CPI, an estimated LTV method.
- B: thought-leader ads, high-intent search, retargeting; sales line (PQL, demo, POC, security questionnaire library, SOC 2 decision); K8 reads NRR, GRR, an expansion move, AI gross margin.
- T: developer content sponsorship and integration partners; K8 reads positive margin per action and a measured external checkout.
- Mode B: if paid stopping drops installs to zero, fix organic and store first (F6, F7) before raising paid; keep old and new brand keywords after a rebrand and read keyword reports at day 14 and 28.

## Verification

- `state.py progress` shows the plan and production steps done; every execution step has a matching approval and verification (`state.py audit` 0).
- `F8/kanal-plani.md` holds a `meta:` line; `budget.py status` shows `ad_spend` within cap.
- `gate.py check <app>/state.json K8` exits 0 before the package is shown.

## Pitfalls

- Opening paid in branch C before K7, or anywhere before K5.event PASS.
- Writing a weekly proposal and treating it as approval to change a budget.
- Reading ad data through a connection that also grants write scope.
- Keeping a parallel KPI table in F8 instead of feeding the Monday table.
