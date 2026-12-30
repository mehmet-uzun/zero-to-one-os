# reklam-buyume

Ücretli reklam, CRO, A/B, büyüme deneyleri, fiyatlandırma

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `paid-media-audit` | workflow (registered) | Full multi-platform ad account audit: evidence check, parallel read-only workers per platform and cross-platform slice, deterministic health score, prioritized action plan, report. Reklam hesabı… | Workflow tool, name `z2o-os:paid-media-audit` or scriptPath `<core>/workflows/paid-media-audit.js` (Claude Code only; elsewhere read the script) |
| `ad-audit-worker` | agent | Internal worker only: evaluates one ad audit slice (single platform, tracking, budget, creative, policy or regulatory) read-only and returns schema-valid findings; dispatched by paid-media-audit. Tek… | read and follow `library/reklam-buyume/ad-audit-worker/SKILL.md` |
| `ad-creative-studio` | skill | Write and audit ad creative grounded in evidence: ad copy, RSA headlines, social ad text, creative briefs, concept slates, iteration from performance, creative fatigue, competitor ad library notes… | read and follow `library/reklam-buyume/ad-creative-studio/SKILL.md` |
| `conversion-optimization` | skill | Diagnose and fix conversion on owned surfaces: landing page and ad-to-page message match, forms, signup flow, onboarding and activation, popups, paywall, cancel flow, failed-payment recovery. CRO… | read and follow `library/reklam-buyume/conversion-optimization/SKILL.md` |
| `experiment-program` | skill | Design, size and read live A/B or split tests: hypothesis pre-registration, sample size and duration, SRM check, significance readout, holdout, ICE-ranked experiment backlog and ledger. A/B testi… | read and follow `library/reklam-buyume/experiment-program/SKILL.md` |
| `growth-strategy` | skill | Build a growth or marketing plan beyond paid ads: AARRR plan, 90-day to 12-month roadmap, channel selection, idea backlog, evidence-led launch campaign with a max acquisition cost, referral or… | read and follow `library/reklam-buyume/growth-strategy/SKILL.md` |
| `marketing-measurement` | skill | Marketing tracking and attribution: tracking plan, event taxonomy, conversion tracking setup or debugging, server-side events, consent, UTM, attribution model, platform numbers disagree, MMM… | read and follow `library/reklam-buyume/marketing-measurement/SKILL.md` |
| `paid-media-ops` | skill | Plan, budget, monitor and optimize paid ad campaigns: media plan, budget split, ROAS/CPA/MER/break-even math, weekly scorecard, pacing, waste cuts, launch brief. Ücretli reklam planı, bütçe dağılımı… | read and follow `library/reklam-buyume/paid-media-ops/SKILL.md` |
| `pricing-and-offers` | skill | Set product pricing and design offers: pricing model, value metric, packaging and tiers, freemium or trial, willingness to pay, launch price triangulation (buyer price range, competitor prices… | read and follow `library/reklam-buyume/pricing-and-offers/SKILL.md` |
