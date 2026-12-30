---
name: sunset
description: "Sunset protocol after a kill or pivot decision: S1-S9 plan per branch, export window, announcement, sales stop, renewals and refunds, deletion, store and directory removal, domains and accounts, closing report. Irreversible steps are human steps with approval packages. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Sunset

Plan and track the shutdown of an app (or one surface) after the monthly portfolio decision says kill or pivot. The plan lists the S1-S9 steps per branch, the approval package each needs and the order; every irreversible step is done by a person after an approval package and an explicit sentence, and the main session verifies it read-only.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- F9.11 (primary, phase director): `F9/sunset-plani.md` from `templates/sunset-plani.md` and the announcement package `F9/sunset-duyuru-paketi.md`.
- F9.Y2 to F9.Y7: the human steps the plan schedules; F9.12 closing report from `templates/post-mortem.md`.
- A pivot: the old app gets this protocol (or maintenance) while the new hypothesis opens a new app folder in Mode A.

## When not to use

- K9P result is not recorded with `oldur` or `pivot` (`F9/portfoy-karari-{month}.md` holds `karar:`).
- Maintenance mode: no sunset, only health and review rows in F9.
- Executing anything: the agent deletes nothing, removes no listing and closes no account.

## Inputs

- `state.json` (`product.type`, `product.surfaces`, `markets`, `status`), the K9P package and decision record, the subscription law note (`subscription-law` method), privacy inventory from `privacy_compliance`, contracts list (B), directory and host list (T).
- Playbook: `{plugin_root}/docs/playbook/15-f9-olcum-portfoy.md` section 15.8; `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md` sections 18.4 to 18.6.

## Steps

1. S1 decision and scope: K9P decision reference, scope (whole product or one surface), date plan; B adds affected contracts; T adds affected directories and hosts.
2. S2 data inventory and export path: how users download their data; B portable data list and export or API, with switching obligations for EU customers (notice and transition periods from the primary source, labelled until checked); T data and log retention per connection. The export window ends before any deletion starts.
3. S3 announcement calendar (G1, F9.Y2): order in-app, email or push, release note, store description; B written notice and success call; T listing text, README, deprecation note. Texts pass voice and claim checks and go into `F9/sunset-duyuru-paketi.md`.
4. S4 stop new sales (G2, F9.Y3; a price or sales change is also always ask): paywall and IAP products off sale (C), no new contracts or renewal offers (B), new plan sales closed (T).
5. S5 renewals and refunds (G2, F9.Y4): store subscription refunds follow the store's process; B pro-rata per contract; T last usage invoice and remaining credits. Legal periods come only from the subscription law note; unchecked rules stay labelled.
6. S6 data deletion (G2, F9.Y5): after the export window, privacy-law compliant deletion with a deletion confirmation; local files go to trash, never a hard delete; a person deletes.
7. S7 store and directory removal (G2, F9.Y6): store listings, marketplaces, assistant directories, registries, IDE marketplaces, with a deprecation note where the protocol expects one.
8. S8 domains and accounts (G2, F9.Y7): keep the domain and point it to a closure notice (re-registration and impersonation risk); bundle ids, package names and directory slugs are permanent and never reused; account closure is irreversible.
9. S9 closing: the main session records the last human step with `state.py record-human-step` (status handling is the script's, never a manual edit of `state.json`), then the closing report (F9.12) and one lesson candidate.
10. For each S step write a row: `adim | kapi | onay paketi yolu | geri alinabilir mi | UYARI satiri | dogrulama sorgusu | durum`. Irreversible rows carry `UYARI (geri dönüşsüz): <işlem>`; rows with user data leaving the app carry the external data notice.

## Verification

- Every S1-S9 row exists with gate, package path, reversibility and a read-only verification query.
- No deletion row is scheduled before the export window ends.
- After each human step, `state.py audit <app>/state.json` reports 0 unapproved executions and the approval has a verification.

## Pitfalls

- Deleting data before users had the export window.
- Letting a domain lapse; keep it pointed at the closure notice.
- Reusing a bundle id, package name or directory slug for a new app.
- Writing refund or notice periods from memory instead of the subscription law note.
