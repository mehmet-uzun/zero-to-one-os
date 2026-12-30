# aso-mobil

App Store optimizasyonu, mobil uygulama pazarlama

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `aso-rank-report` | workflow (registered) | Read-only App Store keyword rank report for one app of the profile: target keywords per locale, rank in the first 200 of Apple\'s public search, top 3 rivals, rating and count, change against the… | Workflow tool, name `z2o-os:aso-rank-report` or scriptPath `<core>/workflows/aso-rank-report.js` (Claude Code only; elsewhere read the script) |
| `app-ratings-reviews` | skill | Work on app store reviews and ratings: theme and severity triage, reply drafts with escalation timing, rating drop analysis, rating prompt timing, feature requests. Not a listing audit. TR: yorumlara… | read and follow `library/aso-mobil/app-ratings-reviews/SKILL.md` |
| `aso-keyword-researcher` | agent | Research app store keywords and competitor ASO in a separate context: discover competitors, keyword gaps, coverage matrix, keyword scoring. Not for scoring one listing. TR: anahtar kelime bul… | read and follow `library/aso-mobil/aso-keyword-researcher/SKILL.md` |
| `aso-launch-maintenance` | skill | Plan an app store launch or an ongoing ASO routine: dated launch timeline, prelaunch submission checklist, soft launch, maintenance calendar, in-app events. TR: lansman planı, gönderim kontrol… | read and follow `library/aso-mobil/aso-launch-maintenance/SKILL.md` |
| `aso-listing-audit` | skill | Audit or score a live app store listing from a store URL or app name; benchmark it against competitor listings and explain low installs. Not for writing new copy. TR: listemi denetle, ASO skoru… | read and follow `library/aso-mobil/aso-listing-audit/SKILL.md` |
| `aso-metadata-pack` | skill | Write or rewrite app store metadata: title, subtitle, short/long description, iOS keyword field, promo text, what's new, screenshot captions, localization, with char/byte counters. TR: başlık yaz… | read and follow `library/aso-mobil/aso-metadata-pack/SKILL.md` |
| `store-listing-experiment` | skill | Plan or interpret an app store listing experiment: icon, screenshot, video or description variants, sample size, duration, significance. Not web page A/B tests. TR: ikon testi, mağaza A/B testi, kaç… | read and follow `library/aso-mobil/store-listing-experiment/SKILL.md` |
| `aso-plan` | command (registered) | /aso-plan <app> [tam/metadata/rakip/lansman] [platform] [date/TBD]: user-invoked end-to-end ASO run chaining audit, research, metadata, test and launch phases into one action plan. TR: uçtan uca ASO… | `/z2o-commands:aso-plan` (user-invoked: suggest the command to the user) |
