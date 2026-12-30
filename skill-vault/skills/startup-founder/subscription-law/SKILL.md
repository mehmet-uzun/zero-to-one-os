---
name: subscription-law
description: "Subscription consumer law research note per market: renewal notice, cancellation path, withdrawal right, distance-selling information, refunds at sunset. Primary sources only; every rule marked not verified until checked. Not legal advice. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Subscription law

Build a research note that lists, per market, the consumer law rules a subscription app must follow, each tied to a primary source (official legislation text, regulator guidance, store policy). Until a rule is checked against its primary source it carries `dogrulanmadi` and is never used as a decision rule. The note supports a person's legal review; it is not legal advice.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- F6.6 (via the compliance checklist row U7): subscription terms before launch.
- F9.11 (support): refunds, renewal shutdown and notice periods inside the sunset plan.
- After the F2 monetization hypothesis, when the paid model and markets are known.

## When not to use

- Writing the terms of service or the cancel flow copy: `legal_review` and the lifecycle slots use this note as input.
- Store policy rules (account deletion, privacy declarations): the `store-compliance` method.
- Markets the app does not sell in (`state.markets`).

## Inputs

- `state.json` (`markets`, `product.payer`, `product.type`), `F2/monetizasyon-hipotezi.md`, `F2/fiyat-modeli.md` if present, checkout surfaces (store billing, web checkout).
- Playbook: `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md` section 18.6 (scope list), section 18.2 (store billing context); `{plugin_root}/docs/playbook/16-monetizasyon.md` for checkout paths.
- This method runs with profile A (web research): the main session passes the market list and the paid model as text; no app files and no user data reach the research agent.

## Steps

1. Scope rows per market: automatic renewal notice and consent, withdrawal right for digital content and subscriptions and its exceptions, cancellation as easy as sign-up, pre-contract information for distance selling, refunds and notice at sunset. Store billing and web checkout are separate rows when both exist.
2. Primary sources only: for each row find the official text (legislation portal, regulator page, store policy page). Record title, issuer, URL, the date read and the exact article or section. Secondary summaries may point to a source but are never the evidence.
3. Rule extraction: write each rule as one sentence with its conditions, the app surface it touches (paywall, renewal email, cancel flow, refund path) and the article. Mark every rule `dogrulanmadi` until a person checks it against the source text; mark `dogrulandi` only with that person's name role and date.
4. Conflicts and gaps: when sources disagree or a market has no primary source found, write the row as an open question for the legal review; no guess.
5. Design impact table: `kural | yuzey | gereken degisiklik | sahip faz | durum`. Cancel flow design and sunset refund steps depend on this table.
6. Output: in F6 the note is `F6/abonelik-hukuku-{date}.md` and compliance row U7 links it (no catalog step lists this file, so progress does not track it; K6 reads it through row U7); in F9.11 the findings go into the refund and notice rows of the sunset plan. Start the note with "Bu not hukuki tavsiye değildir."

## Verification

- Every rule row has a primary source URL, a read date and an article reference.
- Every rule carries `dogrulanmadi` or `dogrulandi` with a check record; no rule without a label.
- Markets in `state.markets` all appear, with "kaynak bulunamadı" rows where nothing was found.

## Pitfalls

- Turning a blog or vendor summary into a rule.
- Treating the absence of a found rule as permission.
- Mixing store billing and web checkout obligations.
- Letting the research agent see user data or app files; it receives only the market list and model as text.
