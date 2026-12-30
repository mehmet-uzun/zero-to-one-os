---
name: subscription-habit-paywall
description: "Build consumer mobile subscription onboarding, ethical habit/streak loops, RevenueCat/Superwall paywall CRO, churn recovery, and regional Merchant-of-Record / local billing fallbacks where Stripe is unavailable. Mobil abonelik, habit loop, paywall donusum, RevenueCat, Superwall ve bolgesel odeme."
metadata:
  source: "community:original"
  license: "Apache-2.0"
  upstream: "original"
---

# Consumer Subscription Onboarding, Habit Loops & Paywall CRO

Maximize trial-to-paid conversion and 90-day retention for consumer mobile apps (wellbeing, mindfulness, fitness, personalized daily-insight apps) while staying compliant with store rules and regional payment constraints.

## When to use

- Designing a 60-second personalization onboarding quiz leading into an initial value moment and paywall.
- Configuring RevenueCat / Superwall paywall experiments, annual vs monthly anchoring, and win-back churn offers.
- Planning billing architecture for founders operating in regions without direct Stripe support (Apple/Google IAP + web Merchant-of-Record like Paddle/LemonSqueezy or local PSPs like iyzico/PayTR).

## When not to use

- B2B enterprise invoice billing (`payments-integration`).
- Child-directed apps subject to COPPA purchase restrictions (`edtech-curriculum-compliance`).

## Steps

1. **Deliver value before the paywall:** Keep onboarding to 4-6 personalization taps (< 60s), show a tailored preview/plan, and present transparent pricing + trial-end reminder (reduces refund spikes and App Review rejections).
2. **Design ethical habit loops:** Tie daily nudges to user-chosen schedule windows, support streak-freeze/grace days, and focus push notifications on earned relevance rather than guilt spam.
3. **Simulate LTV, store fees, and CAC payback deterministically:**
   ```bash
   python3 scripts/subscription_ltv_paywall_sim.py --installs 5000 --trial-rate 0.12 --paid-conv 0.40 --price 9.99 --monthly-churn 0.14 --fee-pct 15 --cpi 1.40
   ```
   Verify LTV:CAC >= 3.0 before scaling paid user acquisition.
4. **Verify regional billing rails:** Confirm App Store / Play Store Small Business Program (`15%` fee tier) eligibility, and for web checkout choose a supported Merchant-of-Record or local gateway (see `references/guide.md`).

## Verification

- `python3 scripts/subscription_ltv_paywall_sim.py --self-test` exits 0 and target funnel clears LTV:CAC threshold.
- Paywall copy states exact renewal price, cycle, and cancellation path clearly.
