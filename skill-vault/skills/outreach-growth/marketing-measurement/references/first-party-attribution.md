# First-party attribution (own your attribution)

For when the user controls the site or app and wants to instrument attribution themselves, especially for a conversion that completes on a domain they do not own (a hosted booking page, a hosted checkout). Tool-agnostic: any product analytics tool with identify and merge, and any third-party tool with a metadata passthrough and a webhook, fits the pattern.

## The one idea
Join anonymous browsing to the eventual conversion:

```
anonymous visitor            identify() at conversion          breakdown
anonymous id + first-touch   known id (hashed or internal) ->  conversion by first-touch channel
(source, medium, referrer)   merges anonymous history          = where customers come from
```
If identify never fires, every customer looks like they appeared from nowhere. That is the gap.

## Step 0: audit before you build
The costliest mistake is rebuilding what works. Check live data first: do person profiles carry first-touch properties; does a conversion event break down cleanly by channel or read "direct"; is identity keyed by email or by an internal id (this changes every guard below); does the journey survive from the marketing site to a subdomain app. Instrument only the conversions that are genuinely un-joined.

## Step 1: identify at each real conversion
Call identify with a stable id at signup, form success, first purchase. Normalize the id first (trim and lowercase an email) or analytics tools split one person in two. Never send raw email to a third party that does not need it; prefer an internal user id.

## Step 2: stitch a conversion on a domain you do not own
1. **Link decorator at click time.** One document-level capture-phase listener (click and middle-click) appends the visitor's anonymous id to outbound links for the allowed third-party host through the tool's metadata parameter. No per-link edits. For an embedded widget, pass the same id through the embed's metadata config; wait briefly for the id on fresh visits but never block the widget from rendering.
2. **Read the anonymous id safely.** The analytics library may not have loaded yet; fall back to its first-party cookie.
3. **Merge in the webhook.** The third-party tool returns your metadata in its "booking created" or "checkout completed" webhook. Send an identity merge (known id plus the smuggled anonymous id) and the conversion event to your analytics ingestion endpoint. Record `journey_linked` true or false so you can track coverage.
When no id survives (link bypassed the decorator, for example inside an email or PDF), fall back to email-only capture with `journey_linked` false: you keep the conversion, lose that journey.

First-touch survival caveat: a merge carries the anonymous person's events, but if the tool creates profiles only for identified users, the first-touch properties may not land on the merged person. Fix by creating the profile client-side before the visitor leaves for the third-party domain, or by passing the first-touch values through the same metadata and re-asserting them in the webhook with a set-once operation that never overwrites. Verify on a real conversion.

## Step 3: guardrails (do not skip)
- **Anonymity guard, fail closed.** Only ever send the anonymous id. After identify, the current id becomes the user's id; leaking it into a third-party URL, or merging on it, folds unrelated people together and leaks personal data. If the app identifies by email, reject email-shaped ids and cap length. If it identifies by internal id, an at-sign check is useless: test that the current id still equals the device id, and treat an unreadable device id as identified. Rule: when identity is ambiguous, send nothing. A missing journey is a data gap; a wrong merge is corruption.
- **First-touch data quality.** Redirects overwrite the true first touch and inflate direct and referral. Exclude identity-provider and checkout redirect hosts, your own subdomains and dev hosts from referrer classification (usually a settings change, the highest trust per effort, no deploy).
- **Cross-subdomain stitching.** Marketing site and app subdomain must share one analytics project and a cross-subdomain cookie. Expect near-zero first-party numbers until the stitch is verified in production; do not panic at empty data.
  - Interim fallback: attribute a signup to the campaign live in its window only when date, landing page and active UTMs narrow it to exactly one source. With overlapping campaigns, evergreen ads, email sends, branded or direct demand or a shared landing page, mark it `unknown` or low confidence instead of crediting whatever was live.
  - Backfill only records that are missing a source; never overwrite a higher-confidence source with the heuristic; tag backfilled records and keep them visually separate from verified trends so a launch-day cliff is not read as a real shift.
- **Harden the webhook.** Verify the provider's signature; validate the smuggled id (string, length cap, no at-sign); run the analytics call after business-critical work, bounded by a timeout, non-fatal on failure; log the booking id, never the email.

## Step 4: report
- Check the tool's default: many default to last-touch; first-party attribution wants first-touch properties.
- The payoff: conversion event broken down by first-touch source and referring domain; joined to revenue, channel to conversion to revenue.
- Track your own coverage: the `journey_linked` false rate says how many conversions bypassed the stitch.
- Store the full ordered touch path (channel and timestamp per touch), not only first-touch: then you can score the same journeys with `scripts/attribution.py` instead of only reading about the models.

## Step 5: the last mile, into the CRM
A breakdown in an analytics tool is a report; sales and lifecycle act on attribution written on the record.
- Write `source`, `source_confidence` and `source_basis`. Basis is the evidence type: `journey_linked`, `self_reported`, or `campaign_window` (the fallback). Confidence comes from evidence quality, not only basis: a linked touch with clean tags is high, the same touch with missing tags lower, a specific self-report can be high and a vague one low.
- Add a paid vs non-paid read from the medium. Mark paid only from explicit paid mediums (cpc, ppc, paid-social, display, paid, sponsored). Classify the rest into a small configurable set: owned (email, push, SMS), earned (organic search and social, referral), direct (no medium: unknown, not organic), unknown. A partner or affiliate referral is closer to paid.
- Roll up to the account for B2B (see [by-business-type.md](by-business-type.md)); exclude free-mail domains from domain matching.
- How pipeline and lifecycle then use the source (routing, scoring, nurture branching) is the revenue-operations methods' job; this runbook ends at a trustworthy labeled source on the record.

## Verification
- Click a booking link: the URL carries the anonymous id parameter.
- Identify a test user in the console, click again: the parameter must NOT appear (guard works); reset afterwards.
- Post a hand-built webhook payload to your endpoint: expect an OK response and a merged person.
- After shipping: the first real webhook log shows `journey_linked` true.
- Start on the marketing site, sign up in the app, and confirm the person carries the original first-touch source.

## Adapting to other stacks
Anonymous id (device or anonymous id), merge call (identify with known id and the anonymous id, or an alias), ingestion (the tool's HTTP API or measurement protocol), third-party passthrough (metadata field, client reference id, or tracking parameters; some booking tools carry only the standard UTM parameters plus a CRM id, so map the anonymous id into a supported UTM such as `utm_term` instead of a free-form metadata parameter), first-touch properties (the tool's initial-source properties). The shape never changes: grab the anonymous id, carry it across the boundary, merge on the far side, break the conversion down by first-touch.
