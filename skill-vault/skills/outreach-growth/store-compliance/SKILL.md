---
name: store-compliance
description: "Store and platform compliance gate before launch: U1-U15 checklist with status, evidence and date per row; store policy, privacy declarations, subscription terms, claims, AI labels, accessibility, directory policies. Prepares evidence only; no legal advice. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Store compliance

Fill the launch compliance checklist (U1-U15) for one app, one row per item, each with status, evidence and check date, so the K6 compliance criterion can be judged in a separate context. The method collects and cites evidence; it does not give legal advice and does not change the app, the listing or any store setting.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- F6.6 (primary): write `F6/uyum-checklist.md` from `templates/uyum-kontrol-listesi.md`.
- F6.2 (support): the policy part of the metadata check (forbidden phrases, rating use, creative asset rules) before the ASO pack is final.
- Mode B diagnosis wants a quick list of missing store policy items (each missing one is a P0 candidate).

## When not to use

- Writing privacy policy, terms or a DPA from scratch: that is the `privacy_compliance` and `legal_review` slots; this method only checks that they exist and are live.
- Researching subscription consumer law per market: use the `subscription-law` method; this checklist row U7 links its note.
- Security scanning: the `security_review` slot; row U15 only links its result.

## Inputs

- App folder, `state.json` (`product.type`, `product.surfaces`, `markets`, `product.hybrid`), `F2/anayasa.md` (forbidden claims), `F4/a11y-matrisi.md`, the latest `F5/guvenlik-raporu-{date}.md`, the F6 creative bank and ASO pack.
- Playbook: `{plugin_root}/docs/playbook/12-f6-lansman-hazirligi.md` section 12.4; `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md` sections 18.1 to 18.8.
- `_slot` files the main session wrote (for example a `store_compliance` slot result or a `curl -D-` output).

## Steps

1. Applicability first. For each U row decide `uygulanir` or `uygulanmaz` from branch and surfaces: iOS-only rows need ios, Android-only rows need android, U13 is branch B, U14 is branch T (and B with integrations), U11 and U12 are branch C store creative. A row that does not apply gets status `uygulanmaz` and a one-line reason; it is never left empty.
2. Evidence per applicable row. Evidence is a file path in the app folder, a URL with the date it was read, a store console screenshot path the person provided, or a `_slot` output. A claim without evidence stays `kirmizi`.
3. Status values: `yesil` (evidence shows the requirement is met), `kirmizi` (missing, failed or unproven), `uygulanmaz`. Never write `yesil` on the strength of a plan or a promise.
4. Dated rules: platform deadlines (SDK level, target API, page size, age rating questions) change; copy the date and source from the playbook row and mark the row `dogrulanmadi` when the source is not first-party. The person re-checks dated rows in the store console before submission.
5. Claims (U8): compare listing, landing and creative text against the forbidden list in `F2/anayasa.md` and the store metadata rules; list every hit with file and line. The semantic judgement goes to the `claims_check` slot in a separate context.
6. AI labels (U9): every AI-generated realistic person or event in the creative bank has a visible label; machine-readable marking when the app itself generates media.
7. Subscription terms (U7): link the `subscription-law` note; without it the row is `kirmizi` and K6.ortak.uyum is at most CONCERNS.
8. Summary at the top of the file: counts of `yesil`, `kirmizi`, `uygulanmaz`, the list of red rows with the owner who can close each, and which rows need a person to check a console.

## Verification

- Every U1-U15 row is present once with a status from the three values; no `[...]` placeholder is left.
- Every `yesil` row has an evidence cell that points to an existing file or a dated URL.
- `gate.py check` and the separate-context review read the same file; the reviewer's verdict, not this method, decides K6.ortak.uyum.

## Pitfalls

- Marking privacy declarations green from the privacy policy alone; nutrition label, privacy manifest and data safety form are separate evidence.
- Treating the playbook's dated rules as permanent; dates are checked again at submission.
- Writing legal conclusions; write "hukuki tavsiye değildir" in the summary and route open questions to `legal_review`.
- Pasting user data into the checklist as evidence.
