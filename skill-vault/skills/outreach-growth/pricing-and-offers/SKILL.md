---
name: pricing-and-offers
description: "Set product pricing and design offers: pricing model, value metric, tiers, freemium or trial, willingness to pay, launch price, price increase, price page audit, guarantee, bonus. Fiyatlandırma, paket katmanları, fiyat artışı, lansman fiyatı. Tekil anlaşma indirimi değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Pricing and offers

Choose how to charge, how much to test, how to package, and how to wrap the price in an offer a buyer believes. The skill recommends a model and a range; a human chooses the number.

## When to use
- Choosing or revisiting a pricing model, value metric, tiers, free tier or trial.
- Willingness-to-pay research, a price increase, a price page audit.
- Building or repairing an offer: guarantee, bonuses, honest scarcity, positioning of the value.
- Setting a launch price from buyer price answers (survey or simulated panel), competitor prices and contribution margin.

## When not to use
- Approving a discount on a single deal (deal desk) or negotiating a contract.
- In-app paywall screens, cancel offers, signup or onboarding mechanics: conversion-optimization.
- Running the price test itself: experiment-program.
- Brand positioning or company-wide revenue strategy: strategy skills.

## Steps
1. **Context.** Ask only what is missing: product type, current pricing, market segment, go-to-market (self-serve, sales-led, hybrid), value delivered and alternatives, competitor pricing, conversion, ARPU, churn, customer pricing feedback, goal (growth, revenue, profit). Ask the six forcing questions in [references/willingness-to-pay.md](references/willingness-to-pay.md) one at a time.
2. **Pick the mode** and open only that reference:
   | Need | Do | Reference |
   |---|---|---|
   | Model, metric, tiers, free tier, enterprise | `python3 scripts/model_picker.py --input brief.json`, then `python3 scripts/packaging_check.py --input features.json` | [pricing-models-tiers.md](references/pricing-models-tiers.md) |
   | What will they pay | `python3 scripts/wtp_analyzer.py --input survey.json` (or `--csv`, `--dir panel`, `--price X`, `--currency TRY`) | [willingness-to-pay.md](references/willingness-to-pay.md) |
   | Launch price: range x competitors x margin, two-price test | `python3 scripts/wtp_analyzer.py --dir panel --price X --currency TRY --variable-cost C --tax-rate 0.20 --price-includes-tax --json` | [price-triangulation.md](references/price-triangulation.md) |
   | Raise prices | `python3 scripts/price_increase.py --customers N --arpu X --increase P` | [price-increase-rollout.md](references/price-increase-rollout.md) |
   | Audit a price page | paste test plus 10-dimension rubric | [pricing-page-teardown.md](references/pricing-page-teardown.md) |
   | Offer, guarantee, bonus, scarcity | value-equation diagnostic loop; Obstacle-to-stack from buyer objections; same-seed retest | [offer-design.md](references/offer-design.md) |
   | Price psychology for variants | | [price-psychology.md](references/price-psychology.md) |
3. **Output a model and a range, never a bare price** (tier decision table and no-bare-price rule in [pricing-models-tiers.md](references/pricing-models-tiers.md)). State assumptions, confidence, and what evidence would change the recommendation. Sample sizes under 30 make survey results directional only.
4. **Surface triggers unasked:** trial-to-paid above 40% (likely underpriced), monthly churn above 5% (fix churn before raising price), price unchanged 2+ years, ultra-low first price, discounting to acquire.
5. **Define the test.** Price and offer changes are validated with experiment-program: new customers first, pre-set thresholds, judge on net revenue and retention. Hand price-page conversion work to conversion-optimization.
6. **Deliver** the recommendation with the checklist: persona defined, competitors researched, value metric identified, WTP evidence, features mapped to tiers, tier count and differentiation, annual-discount strategy, enterprise or custom tier, rollout plan.

## Verification
- Every recommendation names its evidence (data, survey N, script output) or is marked an untested hypothesis.
- The output is a model plus a range with trade-offs and a test plan, not a bare number.
- Offer proposals state which value-equation lever is the binding constraint and use only real scarcity.
- Every price names its currency and tax basis (shelf with KDV, VAT or sales tax, or net); margin is computed on the net price and no candidate sits below variable cost without saying so.
- Simulated panel ranges and same-seed retests are labelled simulated, never customer evidence.
- `python3 scripts/test_pricing_scripts.py` and `python3 scripts/test_wtp_analyzer.py` pass if scripts were modified.

## Pitfalls
- Pricing from cost or from a competitor's price list instead of value.
- Pricing ultra-low to "reduce friction"; false traction, hard to undo.
- Treating the Van Westendorp output as the price, or using it with fewer than 30 respondents.
- Comparing a tax-included shelf price with a net cost or a net competitor price; counting collected tax as revenue.
- Re-running a simulated panel until it says yes.
- Choosing value-based pricing without a measurable value metric.
- Designing tiers before choosing the model; a feature dump in the top tier; no upgrade trigger.
- Discounting to acquire; fake countdowns; inflated bonus values; unconditional guarantees on high-touch work.
- Flipping a price for the whole base at once instead of rolling it out.
- Showing only check marks or images for prices on the page.

## Requirements
Python 3 standard library only. Survey data for WTP is the user's own; no paid service is needed.

## References
- [references/pricing-models-tiers.md](references/pricing-models-tiers.md)
- [references/willingness-to-pay.md](references/willingness-to-pay.md)
- [references/price-triangulation.md](references/price-triangulation.md)
- [references/price-increase-rollout.md](references/price-increase-rollout.md)
- [references/pricing-page-teardown.md](references/pricing-page-teardown.md)
- [references/offer-design.md](references/offer-design.md)
- [references/price-psychology.md](references/price-psychology.md)
