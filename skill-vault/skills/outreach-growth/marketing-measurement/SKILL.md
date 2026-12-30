---
name: marketing-measurement
description: "Marketing tracking and attribution: tracking plan, event taxonomy, conversion setup and debug, server-side events, consent, UTM, attribution model, numbers disagree, MMM, incrementality. Türkçe: dönüşüm takibi, atıf modeli. Not app telemetry."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Marketing Measurement

Answer "which conversions are real and where did they come from" with a tracking plan every event of which serves a decision, a defensible attribution view, and one source of truth for counts.

## When to use
- Build or audit a tracking plan and event taxonomy; set up, audit or debug conversion tracking.
- Browser and server (conversion interface) events, deduplication, consent, data minimization.
- UTM conventions and per-publication attribution codes.
- Choose or interpret an attribution model; platforms, analytics and CRM disagree; "what is my real acquisition cost".
- Decide between multi-touch attribution, mix modeling and incrementality for the data you have.
- Build your own first-party attribution, including a conversion on a third-party domain.
- Funnel, ROI and ROAS calculations from real exports.

## When not to use
- Product or application telemetry, performance monitoring, error tracking: observability methods.
- Designing the experiment itself (sample size, readout): `experiment-program`. This method names when an experiment is the right tool.
- Ad account changes, bids, budgets: `paid-media-ops`. Page conversion tests: `conversion-optimization`.
- Legal compliance posture (privacy law analysis): the compliance methods. This method wires consent technically.

## Requirements
None required. Scripts need `python3` (3.8+, standard library only). Optional inputs: exports from the ad platforms, analytics and CRM (CSV or JSON), journey-level touch data, a backend order or revenue export, an existing tracking plan. The user's analytics, tag manager and CRM are their own choice; products named by users are examples, not requirements.

## Core rules
1. **Every event serves a decision.** Start from the questions and the actions you would take.
2. **One source of truth for counts** (backend or CRM, where money is real). Platforms explain where conversions came from; they never redefine how many, and are never summed.
3. **Attribution is directional, not truth.** Every model encodes an opinion; show first-touch and last-touch side by side on long cycles; pair one consistent model with an out-of-model check (self-reported source, a holdout).
4. **Comparability gate.** No aggregation of numbers whose definitions differ (event, value, window, view vs click scope, counting, dedup id, timezone, currency, model, modeled data). Report them side by side with definitions.
5. **Pick the method by data maturity**, not spend alone: mix modeling needs 1-2 years of weekly data with real spend variance; never read a missing spend week as zero.
6. **Fail closed on identity.** When it is ambiguous, send nothing. Hashing does not legitimize collecting data you do not need.
7. Report only real data. Never present modeled, estimated or placeholder figures as confirmed results.

## Choose a mode

| Request | Mode | Go to |
|---|---|---|
| "Set up tracking", new site or product | Plan | Steps A |
| "Audit our tracking", numbers look wrong | Audit | Steps B |
| An event is missing or duplicated | Debug | [references/debugging-playbook.md](references/debugging-playbook.md) |
| Which channel drives revenue, model choice | Readout | Steps C |
| Sources disagree | Reconcile | Steps D |
| Server events, consent | Server-side audit | [references/server-side-and-consent.md](references/server-side-and-consent.md) |
| Track a booking or checkout on another domain | First-party build | [references/first-party-attribution.md](references/first-party-attribution.md) |
| Links, campaigns, creators, posts | UTM and codes | [references/utm-and-codes.md](references/utm-and-codes.md) |

## Steps A: tracking plan (setup)
1. Context: decisions the data will inform, primary conversions and micro-conversions, business type, stack and who implements, consent obligations, what is tracked today, paid channels (they need conversion signals).
2. Draft: `python3 scripts/tracking_plan.py plan input.json` (or `plan --json`). Review every event name against [references/event-taxonomy.md](references/event-taxonomy.md); delete events with no decision.
3. Lint: `python3 scripts/tracking_plan.py lint plan.json` until clean (naming, decision, required properties, value with currency, personal-data-looking properties).
4. Implementation order: register dimensions, build data layer or SDK pushes, test in preview and debug view and network, mark few conversions, link ad platforms, exclude internal traffic, wire consent before any tag fires, then reconcile with the backend for a week.
5. Validate recorded events: `python3 scripts/tracking_plan.py check plan.json events.ndjson` (exit 1 on unknown events or missing required properties).

## Steps B: audit existing tracking
1. Inventory events and tags; compare with the plan or with a standard funnel for the business type.
2. Run the proactive checks in [references/event-taxonomy.md](references/event-taxonomy.md): events on every page load, missing user id, platform vs analytics mismatch, no consent, single-page-app paths, paid traffic as direct.
3. Check duplicates (two configuration tags, built-in plus manual events, router double page views, browser plus server without a shared event id).
4. Compare totals with the backend for a full period; list deltas with causes.
5. Output: gap analysis, a data-quality list ordered by decision impact, fixes with owner and verification step. Tag findings verified, estimated or assumed.

## Steps C: attribution readout
1. State the decision it informs (for example next quarter's budget) and the business type ([references/by-business-type.md](references/by-business-type.md)).
2. Name the source of truth for the count.
3. If journey data exists: `python3 scripts/attribution.py journeys.json` shows six models, the first-vs-last spread, and a warning when direct holds a large share of credit or there are few conversions.
4. Choose by [references/attribution-models.md](references/attribution-models.md) (short cycle: last non-direct plus survey; long B2B: position-based with first and last alongside; high volume digital: data-driven (Google recommends about 200 conversions and 2,000 interactions per 30 days; below that it tends to last-click) validated by experiment; offline and brand heavy: mix modeling plus incrementality).
5. Add the out-of-model check: self-reported source at conversion; propose the one experiment worth running ([references/measurement-paradigms.md](references/measurement-paradigms.md)).
6. Deliver the readout format in [references/reconciliation.md](references/reconciliation.md): question, source of truth, what each source says (de-duplicated), model comparison, confidence and gaps, recommendation. Funnel and cost views: `scripts/funnel.py`, `scripts/roi.py`.

## Steps D: reconcile conflicting numbers
1. Collect each source's definition (the ten gate fields) with its counts.
2. `python3 scripts/reconcile.py sources.json`. Exit 2: not comparable, show side by side and say which fields differ; do not total. Exit 0: totals and overlap against the source of truth.
3. Explain the gap by source bias (platform over-claiming, analytics dumping into direct, CRM entry, survey recall) and the blind spots (direct, branded search, dark social, assistant traffic).
4. Read direction, not absolute match; use self-reported source or a holdout as tiebreaker; report claimed vs verifiable vs delta.

## Experiments vs models
Models split credit inside tracked data; only experiments measure cause. When two channels claim the same conversions, or when a decision is expensive to get wrong, recommend a holdout (geo, ghost ads, public-service-ad, on/off, holdout audience) and hand design to `experiment-program`. Incremental cost per conversion (spend over incremental conversions) is the number that should move budget.

## Output standards
- Bottom line first, then evidence. Every finding has what, why, how, owner and a date or verification step.
- Currency, date window, attribution window and denominators beside every material number.
- Quote definitions, not just numbers.

## Verification
- Plan: lint passes, every event has a decision, recorded sample events pass `check`.
- Tracking: each event seen in the network payload and the debug view with parameters; denied-consent path tested; backend totals within a stated tolerance for a full week.
- Readout: source of truth named; no platform numbers summed; first-touch and last-touch shown for long cycles; blind spots stated; at least one out-of-model check proposed.
- Scripts: `cd` into this skill folder and run `python3 -m unittest discover -s tests -v` (22 tests, no dependencies).

## Pitfalls
- Summing platform conversions; treating the loudest platform as truth.
- A large direct or branded-search share read as a channel rather than a measurement gap.
- Switching models to flatter a channel.
- Marking every event a conversion; sending personal data in properties.
- Server events without a shared event id (double counting); hashing as a pretext for over-collection.
- Presenting first-click, linear, time-decay or position-based as selectable in Google Ads or GA4 (retired 2023; compute them on your own path data).
- Turning a platform-vs-analytics gap into a multiplier, or a survey share into credit share without a holdout.
- Treating a short test or tiny sample as a verdict; treating a missing spend week as zero in mix modeling.
- Over-modeling a small account: clean UTMs, last non-direct and a survey beat an elaborate model.
- Changing production tracking during an audit.

## References
- [references/event-taxonomy.md](references/event-taxonomy.md): naming, properties, event library, conversions, proactive checks.
- [references/attribution-models.md](references/attribution-models.md): six models on one journey, data-driven attribution, choosing.
- [references/measurement-paradigms.md](references/measurement-paradigms.md): MTA, mix modeling, incrementality, reading a test.
- [references/by-business-type.md](references/by-business-type.md): B2B, commerce, blended.
- [references/reconciliation.md](references/reconciliation.md): comparability gate, source bias, blind spots, readout format.
- [references/server-side-and-consent.md](references/server-side-and-consent.md): browser and server events, dedup, consent, minimization.
- [references/first-party-attribution.md](references/first-party-attribution.md): identity join, third-party stitch, guardrails, CRM last mile.
- [references/utm-and-codes.md](references/utm-and-codes.md): UTM rules and attribution code registry.
- [references/debugging-playbook.md](references/debugging-playbook.md): layered debugging and checklist.
- Scripts: `scripts/tracking_plan.py`, `attribution.py`, `reconcile.py`, `funnel.py`, `roi.py`, `utm_registry.py`; sample data in `examples/`.
