---
name: rebrand
description: "Mode B rebrand impact analysis for a live app or tool: permanent identifier check, new-name gate, keyword traffic share, old-name bridge, rating reset rule, user communication checklist, deferral rule; the human ships it. TR: rebrand, yeniden adlandırma, etki analizi, puan sıfırlama"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Rebrand impact analysis

Decide whether and how a live product changes its visible name, and list every asset, listing and channel the change touches, with the rules that protect search traffic, ratings and users.

## When to use

- Step F3.7 through the `rebrand` slot, Mode B only, when F2 decided the position changes or the diagnosis scored the brand dimension 1 or lower (`F1/karar.md` has `rebrand: evet`).
- Preparing the Mode B rebrand store pack in F3.12.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- A new product (Mode A): there is nothing to migrate; use the name gate only.
- Mode B without a rebrand decision: F3 documents the existing brand instead.
- A redesign without a name change: F4 redesign rules (F4H.10) apply.
- Submitting the new metadata, icon or screenshots: the human does it after G1.

## Steps

1. **Permanent identifiers stay.** Confirm from `F3/marka-platformu.md` and the store records that the iOS bundle ID, Android package name and directory slug do not change. A rebrand is a version update: on iOS the name changes when a new version is created (or the version state allows it); name, subtitle, icon, screenshots and keywords change in the same version. Changing the Android package name creates a new app and loses users, reviews and ratings; never propose it.
2. **New name gate.** Run the `name-gate` method for every new candidate; only a fully green name continues.
3. **Keyword traffic share.** Measure the share of search-sourced installs that come from keywords in the current name (store search source report from the manual export in `F1/raw/`, or an ASO tool export). Only a V-profile agent or the main session reads the raw export; the brand lead gets the aggregate table.
4. **Deferral rule.** When branded search makes up most installs, defer the rebrand and write the reason; the exact threshold is calibrated on the first real Mode B run and written with its source.
5. **Old-name bridge.** Keep the old name for one or two versions in the subtitle or description ("formerly X").
6. **Paid brand protection.** Keep old and new brand keywords in search ads for about 60 days; this spends the `ad_spend` bucket and is always-ask (AA approval packet).
7. **iOS rating reset decision.** Default: no reset. Reset only when the current rating is below 4.0 and the new version provably fixes the main complaint, with the in-app rating prompt flow ready (at most three prompts per 365 days). A reset affects every country at once and cannot be undone after release; written reviews stay. Google Play has no reset; the visible rating weights recent ratings and recovers with good versions.
8. **User communication checklist (not a gate criterion).** Two weeks ahead an in-app banner and an email; old name in the release notes; a one-screen explanation on first launch if the icon changes; 301 redirect from the old domain; old name in social bios for 90 days. Label it `doğrulanmadı` (practice rule, no primary source).
9. **Day 14 and day 28 check.** Keyword rank report and conversion comparison; on a drop, extend the old-name bridge.
10. **Dal notes.** B: contracts, invoices and marketplace listings carry the new name; customers hear it from their account owner. T: the directory slug stays; only the visible name and description change; a changed install command or package name ships with a deprecation note.
11. **Relaunch link.** If the new name ships with a new interface, the interface goes out as an opt-in beta with staged rollout and no forced migration without feature parity.
12. Write `F3/rebrand-etki-analizi.md`: decision (go, defer, no) with reason, the impact table (asset, location, owner, change, approval needed: G1, AA or none, rollback), the measured keyword share with source and date, the rating decision with the rule applied, the communication checklist and the day 14 and 28 checks.

## Verification

- The impact table covers the store listing (name, subtitle, keywords, icon, screenshots, description) for every store and locale, the website and domain, social profiles, ads, in-app strings, email templates and legal pages.
- The keyword traffic share has a number, a source file and a period.
- The rating decision names the rule and the current rating with its date.
- `K3.B_mod.rebrand` evidence is present: keyword share measured and the reset decision written.

## Pitfalls

- Renaming the bundle ID or package name "to match the brand".
- Resetting the iOS rating by default; it cannot be undone after release.
- Dropping the old name immediately and losing branded search.
- Shipping name, icon and screenshots in different versions.
- Forgetting paid search protection, or starting it without an AA approval.

## References

- `{plugin_root}/docs/playbook/09-f3-marka.md`: 9.6 rebrand protocol (steps 1-10, deferral rule, relaunch link), 9.2 permanent identifiers.
- `{plugin_root}/docs/playbook/10-f4-urun-ux.md`: 10.10 redesign rules.
- Gate criterion: `K3.B_mod.rebrand` in `.appbuilder/gates/K3.yaml`.
- Related methods: `name-gate`, `f3-brand`.
