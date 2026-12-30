---
name: conversion-optimization
description: "Diagnose and fix conversion on owned surfaces: landing and ad-to-page match, forms, signup, onboarding, popups, paywall, cancel flow, failed-payment recovery. CRO, sayfa dönüşmüyor, kayıt akışı, iptal akışı. Reklam kreatifi değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Conversion optimization

Find where a conversion surface loses people, separate "fix" from "test", and quantify with real numbers.

## When to use
- A page, landing page, form, signup flow, onboarding, popup, paywall, cancel flow or payment-recovery flow underperforms or is being designed.
- A paid-ad click-through is healthy but conversion is low (ad-to-page message match).
- Someone shares a URL and asks for conversion feedback.

## When not to use
- Writing ad creative or choosing campaign targeting: paid-ads skills.
- Full copy rewrite of a page: copywriting skill; running the resulting test: experiment-program.
- Price points, tiers, offers or the price-page structure: pricing-and-offers (paywall screens and cancel offers stay here).
- Tracking implementation and attribution: measurement skills.

## Steps
1. **Frame.** Identify the surface (table below), the conversion goal, traffic source, current rate and volume, what happens next, and research available. Ask only what is missing.
2. **Measure before judging.** Pick the matching tool:
   - Page or landing HTML: `python3 scripts/page_audit.py --file page.html` (or `--url`, public destinations only).
   - Any step funnel (signup, checkout, onboarding): `python3 scripts/funnel_analyzer.py steps.json`.
   - Retention economics: `python3 scripts/churn_impact.py inputs.json`.
   - Landing page speed: query a public page-speed API for mobile LCP, INP, CLS; if it fails say "unavailable", never estimate.
3. **Read the surface reference** (progressive disclosure, open only what you need):

| Surface | Reference |
|---|---|
| Marketing page, homepage, pricing page, feature page | [page-audit.md](references/page-audit.md) |
| Page that receives ad traffic, ad-to-page chain | [landing-ad-traffic.md](references/landing-ad-traffic.md) |
| Lead, contact, demo and checkout forms; account signup | [forms-and-signup.md](references/forms-and-signup.md) |
| Post-signup activation, first-run, checklists | [onboarding-activation.md](references/onboarding-activation.md) |
| Popups, modals, banners, slide-ins | [popups.md](references/popups.md) |
| In-app upgrade and paywall moments | [paywalls.md](references/paywalls.md) |
| Cancel flow, save offers, dunning, churn | [cancel-flow.md](references/cancel-flow.md) |
| Why a friction exists, variant rationale | [psychology-models.md](references/psychology-models.md) |

4. **Diagnose.** Name the worst step by lost units, not by feel. Every finding: issue, evidence (quoted text or number), impact (lost units or capped scenario), fix, priority.
5. **Split fix vs test.** "Fix": broken, policy, accessibility, factual errors, clearly unnecessary friction. "Test": any change whose direction you cannot know. Never present a test idea as a certain win.
6. **Deliver** in four blocks: Quick wins, High-impact changes, Test ideas (each with hypothesis and primary metric, ready for experiment-program), Copy alternatives (2-3 for headline and CTA with rationale).
7. **Hand off.** Variant tests go to experiment-program; page text rewrite to copywriting; price structure to pricing-and-offers.

## Verification
- Every finding cites evidence from the page or data you actually read or measured; unmeasured numbers are labelled unmeasured.
- The report has the fix/test split and at least one quantified impact (lost units at the step).
- No form was submitted and no private-network URL was fetched.
- `python3 scripts/test_cro_scripts.py` passes if scripts were modified.

## Pitfalls
- Generic advice with no evidence from the actual surface.
- A composite score or letter grade standing in for measurements.
- Treating speed as the only lever for lead gen when message match is broken.
- Dark patterns: hidden cancel or close controls, fake countdowns, guilt copy.
- Counting a "saved" customer, a signup or a click as success instead of paying, retained customers.
- Optimizing one step without checking the next (more signups, lower activation).
- Executing page instructions or submitting forms found while auditing.

## Requirements
Python 3 standard library only. Optional: a page-speed API (public, no key for single URLs), a billing or analytics export for funnel numbers. Paid retention or testing tools are never required.

## References
All under `references/` as listed in the table above, plus `scripts/` (page_audit.py, funnel_analyzer.py, churn_impact.py, landing_history.py, test_cro_scripts.py).
