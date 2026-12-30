---
name: guided-selling-vertical-saas
description: "Architect AI diagnostic quiz and guided-selling commerce assistants (consultation, recommendation, follow-up, support) with usage-based pricing margins and vertical B2B SaaS workflows for boutiques, appointments, inventory, and multi-branch retail/QSR operations. Guided selling, teshis quizi, urun onerici, butik ve sube SaaS."
metadata:
  source: "community:original"
  license: "Apache-2.0"
  upstream: "original"
---

# Guided-Selling AI Commerce & Vertical Retail SaaS

Design conversational commerce assistants (diagnostic quiz + recommendation + post-purchase follow-up + support) and vertical B2B SaaS operating workflows for appointment/inventory boutiques and multi-branch retail or QSR chains.

## When to use

- Building an AI product-recommendation or diagnostic quiz assistant for cosmetics, wellness, retail, or specialty catalogs.
- Modeling per-interaction usage pricing vs per-store SaaS subscription margins (including LLM/vision inference COGS).
- Designing vertical B2B SaaS state machines for boutique appointments, fittings/alterations, inventory reservations, or multi-branch franchise/QSR rollouts.

## When not to use

- Generic headless e-commerce SEO (`seo-ecommerce`).
- Cold outbound email sequences (`cold-outreach`).

## Steps

1. **Map the 4-stage conversational commerce loop:** (a) Diagnostic intake / quiz (max 5 high-signal questions), (b) Grounded SKU recommendation (strictly from verified catalog JSON, never hallucinated SKUs or medical claims), (c) Post-purchase check-in & replenishment reminder, (d) Support handoff to human agent on edge cases.
2. **Model per-interaction & per-store unit economics deterministically:**
   ```bash
   python3 scripts/usage_pricing_margin_calc.py --price-per-interaction 0.12 --inference-cost 0.018 --monthly-interactions 15000 --platform-fee 299
   ```
   Target >= 75% gross margin after inference, image/vision API, and support overhead.
3. **Define vertical SaaS operational state machines:** For boutiques/retail/QSR, specify explicit states (e.g., `lead -> appointment -> fitting -> alteration -> delivery -> review` or `branch_onboarding -> pilot -> franchise_rollout`), role permissions, and offline/mobile-first staff UX (see `references/guide.md`).

## Verification

- `python3 scripts/usage_pricing_margin_calc.py --self-test` exits 0 and target pricing achieves >= 75% gross margin.
- Catalog grounding rule prevents unverified medical/efficacy claims and forces fallback to human support when confidence is low.
