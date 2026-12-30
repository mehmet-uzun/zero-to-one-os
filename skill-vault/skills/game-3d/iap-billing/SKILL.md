---
name: iap-billing
description: "Implement app billing in F5: store in-app purchases and subscriptions (StoreKit 2, Play Billing, optional SDK) with server-side entitlements, or Stripe subscriptions and usage meters; paywall spec, sandbox tests, no keys in code. TR: uygulama içi satın alma, abonelik, paywall"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# IAP and billing implementation

Build the payment path the F2 monetization hypothesis chose so that only the server grants entitlements, product and price ids come from configuration, and every purchase path is proven in a sandbox before K5.

## When to use

- Step F5.8 through the `iap_billing` slot (`appb-build-lead`, profile K), in the code repo on the working branch.
- Mode B when the diagnosis found billing defects (missing restore, entitlement drift, missing server notifications).
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Choosing prices, plans, trial length or paywall model: that is F2 (`F2/monetizasyon-hipotezi.md`); this method implements it and writes the spec.
- Creating or editing in-app products, prices or subscription groups in App Store Connect or Play Console: a store change the human makes (G1 `store_submission`, price changes AA); this method prepares the list.
- Paywall A/B test design: F9 experiments.

## Requirements

- Code repo path and branch from the prompt; the PRD, `F2/monetizasyon-hipotezi.md`, `F5/event-semasi.md` and `F5/mimari.md` (link to the billing ADR in the code repo's `docs/adr/`).
- Sandbox accounts and test configuration exist or are listed as a human task. The agent never reads store API keys or signing keys (`*.p8`, service account JSON); server code reads them from environment variables set by the human.

## Steps

1. Read the inputs and start `F5/odeme-uygulamasi.md` from `templates/paywall-spec.md`, spec sections first: plans and product ids, paywall position and trigger, trial, offer and restore rules, entitlement names, events, test matrix. Product ids and prices are configuration, never literals in UI code.
2. **Dal C (mobile).**
   - Client: StoreKit 2 on iOS, Google Play Billing Library on Android, optionally a subscription SDK (for example RevenueCat, Superwall or Adapty) as the ADR decided. Restore purchases is reachable from the paywall and settings. Subscription management links to the platform page.
   - Server: entitlement changes come only from App Store Server Notifications V2 and Google Play Real-time developer notifications (or the SDK's webhook), verified server-side (App Store Server API, Play Developer API subscription purchase lookup). The client never says "paid". Handle renewal, grace period, billing retry, expiry, refund and revoke.
   - Paywall rules: placed where the hypothesis says (end of onboarding for a hard paywall, peak moment otherwise); social proof numbers only from real data; no health, certainty or guarantee wording; prices shown from the store's localized price, never hard-coded text.
   - Web checkout or external link: only if F2 decided it (store size thresholds and regional terms are read from the current official pages); otherwise stay on in-app purchase.
3. **Dal B (web).** Stripe Billing: subscription base plus usage or credit layer, trial, refunds, SCA; a `price_version` field on every subscription from day one. A mobile companion sold only to organisations may skip in-app purchase under the store's multiplatform rule; an individual plan on mobile goes back to dal C rules.
4. **Dal T (tools).** Subscription base plus usage overage with a meter event per billable `tool_call`; payment happens on the product's own web account and the tool links to it through OAuth. No upgrade prompts or plan pages inside an AI directory host; only an informational link where the host allows it.
5. **Events.** `paywall_view`, `trial_started` (plan, price) and `purchase` (revenue, currency, plan) with the revenue value from the first commit; names exactly as in `F5/event-semasi.md`.
6. **Tests (test first).** Sandbox purchase, renewal, cancel, expiry, restore on a fresh install, refund or revoke removing the entitlement, server notification replay idempotency, offline launch keeping a valid entitlement. Use StoreKit configuration files and the Apple sandbox, Play license testers, Stripe test mode. Record each command or manual test with its result.
7. **Human store list.** Write the in-app product, subscription group and price list the human creates in the store consoles (G1 approval packet); the agent never logs in to a console.
8. Finish the implementation sections of `F5/odeme-uygulamasi.md`: what changed (files), test results with commands and exit codes, open human tasks.

## Verification

- A test proves the client cannot unlock an entitlement without the server.
- Restore works on a clean install in the sandbox; refund or revoke removes access.
- `grep` over the client code finds no product price strings and no secret keys.
- `trial_started` and `purchase` appear in the test panel with revenue and currency.
- `F5/odeme-uygulamasi.md` has no placeholder and lists every human console task.

## Pitfalls

- Trusting a client-side receipt or purchase callback as proof of payment.
- Shipping without restore purchases (store rejection) or without server notification handling (entitlement drift).
- Hard-coding prices or product ids; a price change is always-ask and must not need a release.
- Reading store API keys or signing keys into the agent context.
- Showing upgrade prompts inside AI directory hosts that forbid them.

## References

- `{plugin_root}/docs/playbook/11-f5-mimari.md`: 11.7 billing implementation, 11.8 purchase events.
- `{plugin_root}/docs/playbook/16-monetizasyon.md`: 16.2 paywall and price design, 16.3 hybrid and credit layer, 16.4 web checkout, 16.7 B2B mobile and hybrid payment.
- `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md`: 18.2 store policies, 18.6 subscription consumer law.
- Template: `templates/paywall-spec.md`.
