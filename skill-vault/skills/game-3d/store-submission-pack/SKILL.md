---
name: store-submission-pack
description: "G1 store submission pack: metadata per locale, custom pages, creative assets, IAP and events, release notes, directory listings, checklist, rollback and post-submission check. A person submits; the agent never uploads or submits. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Store submission pack

Assemble one G1 approval package for a store or directory submission, hand it to a person, and verify the result read-only afterwards. The person submits in the store console or directory portal; the agent never uploads metadata or binaries, never calls a store write API and never reads store API keys.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- F6.11: the phase director writes `F6/magaza-gonderim-paketi.md` from `templates/magaza-gonderim-paketi.md` next to the K6 package.
- F6.12 (support of `human_step_record`): the main session records the approval, the person submits, the main session records the human step.
- F7 store-related publication (for example a relaunch listing change, an overview rating reset decision, a directory listing update) through F7.9 or F7.10.

## When not to use

- Binary upload and build distribution: a G2 item in the build phase, owned by `mobile_release`.
- Social or web publication: `publish_handoff` with an approved content package.
- Price changes: AA (`price_change`), always ask, a separate package.

## Inputs

- App folder; `F6/aso-paketi.md`, `F6/yerellestirme.md`, `F6/magaza-kreatif-brifi.md`, `F6/listeleme-paketi.md` (T), `F6/uyum-checklist.md`, release notes; `state.json` (`markets`, `product.surfaces`).
- Gate mode: the main session runs `python3 "{plugin_root}/scripts/appbuilder_config.py" gate-mode store_submission` and writes the result into the package (it is `human` or `deny`; `deny` ends the step).
- Playbook: `{plugin_root}/docs/playbook/12-f6-lansman-hazirligi.md` sections 12.1, 12.3, 12.9; `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md` section 18.2 (review queue rules).

## Steps

1. One package per submission unit. A store accepts one version submission in review per platform at a time; order packages per platform and say which one goes first. IAP, in-app events, custom product pages and product page tests may travel in one submission when the store allows it; list them as one unit.
2. Content tables: per locale the exact field values (name, subtitle, keyword field, promotional text, description first sentence, short and long description on Play), with character counts and the limit next to each; custom product pages and store listings with their keyword cluster and deep link; creative asset list with file paths, sizes and the AI label column; release notes; IAP names and descriptions; event cards.
3. Files and integrity: every file the person will upload is listed with its app-relative path and sha256 (the main session computes them). The package sha256 is recorded by `state.py record-approval`; changing the package after approval invalidates it.
4. Checklist: deterministic results from the ASO pack check table, the compliance summary (all applicable rows green), product page preview done on device, orientation, language and dark mode, review queue order. Any red item stops the package; write which step must be redone.
5. Warnings: irreversible items get one line `UYARI (geri dönüşsüz): <item>` (an overview rating reset is global and cannot be undone; a bundle id or package name is permanent); external data items get the external data notice.
6. Rollback: what can be reverted (metadata can be edited in a new version, a custom page can be removed) and what cannot.
7. Hand-off: the main session shows the package and waits for an explicit sentence; then `python3 "{plugin_root}/scripts/state.py" record-approval <app>/state.json F6.12 --gate G1 --packet F6/magaza-gonderim-paketi.md --quote-file <file holding user sentence> --action store_submission`.
8. After the person reports the submission: a read-only check (F6.13, `aso_audit`) compares the live listing with the approved values and writes `F6/gonderim-dogrulama-{date}.md`; then `state.py record-human-step <app>/state.json F6.12 --evidence-file <file holding what was checked> --approval <approval id>`. Review status (in review, approved, rejected) is recorded as observed, never assumed.

## Verification

- The package has no `[...]` placeholder, every field shows a count under its limit, every file row has a sha256.
- `state.py audit` reports 0 unapproved executions after the submission is recorded.
- The post-submission check lists each field as equal or different from the approved package.

## Pitfalls

- Sending two version submissions for the same platform at once.
- Editing the package after approval (the sha256 no longer matches; ask again).
- Writing "approved by the user" inside the package; approval exists only as the recorded quote.
- Reading store API keys or using a store write API from the agent.
