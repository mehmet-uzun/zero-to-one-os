---
name: mobile-attribution
description: "Plan and wire mobile install attribution for a consumer app: ad SDK events with revenue, ATT consent flow, SKAdNetwork or AdAttributionKit conversion values, search ads attribution, Play install referrer, MMP decision before paid. TR: mobil atıf, ATT izni, SKAdNetwork, MMP, kurulum kaynağı"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Mobile attribution

Make paid and organic installs traceable to their source without breaking privacy rules: the right events with revenue, a consent flow that respects the user's choice, a conversion value map for privacy-preserving postbacks, and a written decision on whether a mobile measurement partner (MMP) is needed.

## When to use

- Step F5.3 as the `mobile_attribution` support slot of the event schema (dal C, mobile surfaces), and in F5.9 when the events are coded.
- Step F8.1 as support of the paid acquisition plan: the attribution method must be written before ad spend starts.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Web conversion tracking (tags, server-side conversions for websites): use the web measurement library methods.
- Product analytics funnels and cohorts: `product_analytics` slot.
- Buying or configuring ad campaigns: F8 `paid_ads`, after an AA approval.
- Dal B and T without a mobile app: skip; their acquisition is measured on the web and in the tool's own logs.

## Requirements

- `F5/event-semasi.md` draft (event names), `F5/mimari.md` (SDK decisions), `F2/gtm.md` and the F8 channel plan when called from F8.1.
- Network SDK accounts and keys are created by the human; the agent never reads key files. Version details of SKAdNetwork and AdAttributionKit are read from Apple's current documentation at execution time; the playbook marks them unverified.

## Steps

1. **Event set.** Confirm the five core events (`app_installed`, `onboarding_complete`, `first_meaningful_action`, `trial_started`, `purchase`) with `purchase` carrying revenue and currency from the first commit. Mark which events go to ad networks (install, onboarding as qualified install, trial, purchase with value) and which stay internal (`first_meaningful_action`).
2. **Minimum in F5.** An analytics SDK plus the ad network SDK the F2 channel hypothesis names; the MMP decision is deferred until paid acquisition starts (F8, after K7), unless the ADR says otherwise.
3. **iOS consent (ATT).** Ask for tracking permission only after the user saw value (not on first launch); an optional explanation screen before the system prompt; no incentive for allowing; the app works the same when tracking is denied. Write the prompt moment and copy into the event schema file; the copy passes the voice card.
4. **Privacy-preserving attribution (iOS).** Map conversion values to the funnel: coarse values to install, onboarding and purchase; fine values to revenue bands. Register each ad network's identifiers in the app's configuration as their documentation requires. Postbacks are delayed and aggregated; write the measurement windows and that user-level matching is not available.
5. **Search ads attribution (iOS).** Use the platform attribution token flow to attribute search ad installs; record which campaign fields arrive and when.
6. **Android.** Install referrer for source attribution; the Data safety form declares every data type the SDKs collect.
7. **Consent and privacy.** Where the markets require consent for advertising identifiers or tracking (for example EU and Turkish data protection rules), the SDK starts only after consent. Every SDK appears in the privacy manifest and the store privacy declarations; mismatches are a F6 compliance finding.
8. **MMP decision (F8.1).** Needed when more than one paid network runs, when deep links and re-engagement need one source of truth, or when spend makes the measurement fee worth it. Until then: platform reports plus the subscription revenue source compute CPI and revenue per download, and the K8 packet states the attribution method and its blind spots.
9. **Tests.** Each ad-bound event is seen in the network's test events view and the analytics debug view; the consent-denied path sends no tracking identifier. Record commands, screens and results.
10. Write the attribution section into `F5/event-semasi.md` (F5.3) or the attribution note of the F8 channel plan (F8.1): events sent per network, consent moment, conversion value map, test results, MMP decision with reason.

## Verification

- Every ad-bound event has a test result from a network test view and from the analytics debug view.
- The consent-denied path is tested and sends no tracking identifier.
- The conversion value map covers onboarding, trial and purchase.
- The MMP decision (yes or not yet) is written with the reason and the measurement method that replaces it.

## Pitfalls

- Optimising ads on installs instead of purchase value: free users are not payers.
- Showing the tracking prompt on first launch, or gating features on consent.
- Treating delayed aggregated postbacks as user-level data.
- Adding an SDK without updating the privacy manifest and the Data safety form.
- Reading SDK keys or ad account credentials into the agent context.

## References

- `{plugin_root}/docs/playbook/11-f5-mimari.md`: 11.7 default growth stack table, 11.8 event schema and the dal C attribution note.
- `{plugin_root}/docs/playbook/14-f8-buyume.md`: 14.1 paid acquisition (learning-phase event volume, attribution in the K8 packet).
- `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md`: 18.2 store policies, 18.4 data and privacy.
- `{plugin_root}/docs/playbook/17-veri-katmani.md`: 17.2 source inventory.
