---
name: revenue-operations
description: "Design and audit the marketing-to-sales revenue system: lifecycle stages, MQL and SQL definitions, lead scoring, routing, SLAs, pipeline stage hygiene, CRM cleanup, coverage and forecast accuracy. RevOps, lead skorlama, pipeline incelemesi, tahmin doğruluğu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Revenue operations

Design and audit the system that moves a lead from first touch to closed deal: shared stage definitions, scoring, routing, handoff SLAs, pipeline hygiene and CRM data quality (design mode), and measure how healthy the pipeline is and how accurate past forecasts were (analysis mode). Every change to scoring, routing or sequences gets a readback against a baseline before it is promoted.

## When to use

- Marketing and sales disagree on what an MQL or SQL is; leads "aren't getting to sales".
- Setting up or fixing lifecycle stages, lead scoring, lead routing, speed-to-lead or handoff SLAs.
- Deals sit in stages forever, close dates keep slipping, the pipeline "is a mess".
- CRM data is duplicated, incomplete or inconsistent.
- Weekly pipeline review: coverage, conversion, velocity, aging, concentration.
- Monthly or quarterly forecast accuracy review: MAPE, bias, which reps or segments miss.
- Deciding whether a scoring, routing or sequence change actually worked.

## When not to use

- Reviewing one closing deal's discount, margin or terms: `deal-desk`.
- Forward-looking bookings forecast (commit, best case, pipeline projection): `revenue-forecast`. This skill measures past accuracy and current coverage only.
- Company-level unit economics (CAC, LTV, payback, magic number, burn multiple, NRR): `saas-unit-economics`.
- Writing cold emails or sequences: `cold-outreach`; nurture and lifecycle email flows: `lifecycle-messaging`; building prospect lists and the ICP from public sources: `prospect-researcher`.
- Discount policy and approval thresholds: `commercial-terms-governance`. Existing-customer health and churn: `customer-success`.
- A live, self-refreshing KPI dashboard: `live-kpi-dashboard`.

## Principles

1. **One system of record.** Every lead, account and deal lives in one CRM (or one append-only sheet); everything else syncs to it.
2. **Define before you automate.** Agree stage definitions, scoring and routing on paper first; automating a broken process breaks it faster.
3. **Every handoff has an SLA, a tracker and an owner.** Marketing to sales, SDR to AE, AE to CS.
4. **Shared definitions.** If sales will not work what marketing calls an MQL, the definition is wrong.
5. **Read back every change.** No scoring, routing or sequence change is "done" until its metric is compared with a baseline.
6. **Propose before you write.** Bulk CRM edits, merges, owner reassignments and new live automations are persistent changes: show the change set, get the user's approval, apply in small batches, read back.

## Steps

### 0. Context

If the project has a product or marketing context file, read it first. Then collect what is missing, and work with what you have rather than blocking: go-to-market motion (product-led, sales-led, hybrid), ACV range, sales cycle length, current stack (CRM, marketing automation, scheduling, enrichment), how leads are handled today and where they get stuck, monthly lead volume, current MQL definition and SLAs, and the goal (conversion, speed-to-lead, handoff leaks, build from scratch). Pick the mode: design, analysis, or both.

### Design mode

1. **Lifecycle stages.** Define Subscriber, Lead, MQL, SQL, Opportunity, Customer, Evangelist with entry and exit criteria, owner and on-entry actions. An MQL requires fit AND engagement: a perfect-fit company that never engages is not an MQL, and neither is a student downloading every ebook. SQL means a qualifying conversation confirmed at least 2 of budget, authority, need, timeline. Templates: [references/lifecycle-and-sla.md](references/lifecycle-and-sla.md).

2. **Scoring model.** Fit (company, contact, technology), engagement with decay (pricing page is worth more than a blog post), and negative scoring (competitor domains, students, unsubscribes, careers-page-only visitors). Choose the weighting by motion (product-led about 30/70 fit/engagement, mid-market 50/50, enterprise 60/40) and set the threshold by back-testing: score the last 6-12 months of closed-won and closed-lost records, set it just below where 80% of wins land, and tighten if many losses clear it. Recalibrate monthly (high volume) to semi-annually (enterprise). Details: [references/lead-scoring.md](references/lead-scoring.md).

3. **Routing.** Most specific match first (named account, large ACV, product-led team usage, territory), then round-robin with capacity and absence checks, then a fallback queue with its own SLA. Log every decision. Speed-to-lead escalation: owner, then backup at 15 minutes, manager at 30, reassignment at 60. Details: [references/routing-rules.md](references/routing-rules.md).

4. **Handoff SLAs and recycling.** First contact within 4 business hours of MQL, qualify-or-reject decision within 48 hours, escalation on breach. Every rejection carries a reason code (FIT, ENG, QUAL); recycled leads keep their fit score, reset engagement, enter a slower nurture and come back flagged "Recycled MQL". Closed-lost deals are scored for revival by time since close (60-90 days is the sweet spot), value, loss reason (timing and budget revive; bad fit and no need do not) and fresh engagement triggers; approve/reject decisions feed ICP learning once there are 30+ samples. Details: [references/lifecycle-and-sla.md](references/lifecycle-and-sla.md).

5. **Pipeline stages and hygiene.** Observable exit criteria and required fields per stage; stale alert at 2x the stage average; stage-skip alerts; every close-date push needs a reason; deals pushed twice get re-qualified. Details: [references/pipeline-and-forecast.md](references/pipeline-and-forecast.md).

6. **CRM data hygiene.** Dedup keys (email domain, company name, phone), merge priority (CRM over marketing tool, most recent activity per field), required fields by stage, picklists over free text, quarterly audit. When there is no CRM, use an append-only sheet: read existing rows first, then append one row per status change. Filter pitfalls and recipes: [references/automation-recipes.md](references/automation-recipes.md).

7. **Automations.** Map the agreed rules onto the CRM's workflow tool with the recipes in [references/automation-recipes.md](references/automation-recipes.md) (MQL alert, SLA escalation, score-to-MQL, meeting booked, closed-won handoff, stale deal, recycling, digest). Before switching any of them on, show the recipe and get the user's approval; test on a small segment first.

8. **Deal desk hook.** Define when a deal goes to the desk (discount above AE authority, non-standard payment terms, multi-year custom pricing, volume discount beyond published tiers, custom SLA or legal terms) and hand those deals to `deal-desk`.

**Design deliverables**, each a standalone document the team can implement: lifecycle stage document (definitions, owners, SLAs); scoring specification (attributes, points, decay, negatives, threshold, calibration cadence); routing rules (decision tree, fallbacks, escalation); pipeline configuration (stages, exit criteria, required fields, automation triggers); metrics dashboard spec (metric, formula, source, owner, target, cadence). Add platform-specific steps when the CRM is known.

### Analysis mode

1. **Verify the input before running anything.** Export is current (note the export time); every deal has stage, value, close date, owner and age; stage names match the agreed list; closed-lost deals are included (without them win rate is overstated).

2. **Pipeline health.**
   ```bash
   python3 scripts/pipeline_analyzer.py --input pipeline.json --format text
   python3 scripts/pipeline_analyzer.py --input pipeline.json --format json > pipeline_result.json
   ```
   Reads coverage (healthy 3-4x of quota for the same period), snapshot stage conversion, velocity (open opportunities x average won size x win rate / average won cycle), aging (stage thresholds from 2x down to about 1x the average cycle), concentration (one deal above 40% is HIGH, top 3 above 70% is HIGH), per-quarter coverage (with `as_of`: 3x current quarter, 1.5x next) and data quality (missing fields, unknown stages, open deals with past close dates). Input schema: the script docstring and [assets/sample_pipeline.json](assets/sample_pipeline.json).

3. **Cross-check totals** (open pipeline value, deal counts, won value) against the source CRM or sheet before drawing conclusions. A mismatch means the export or a filter is wrong; fix that first.

4. **Forecast accuracy.**
   ```bash
   python3 scripts/forecast_accuracy_tracker.py --input forecast_history.json --format text
   ```
   MAPE ratings: excellent under 10%, good 10-15%, fair 15-25%, poor over 25%. Bias within +/-5% is calibrated; positive is over-forecasting. Break down by rep and segment to find who misses and in which direction. Confirm every period has an actual taken from closed-won records, not from targets.

5. **Write it up** with [assets/pipeline_review_template.md](assets/pipeline_review_template.md) or [assets/forecast_report_template.md](assets/forecast_report_template.md): headline numbers, the 3-5 deals or reps that need action, cleanup list (past close dates, no activity in 14+ days, pushed 3+ times), and actions with owners and dates.

### Readback loop (for every scoring, routing, SLA, sequence or process change)

1. **Before the change:** define the baseline window and the candidate window, the data sources, and one primary metric chosen before looking at results (for example MQL-to-SQL rate, speed-to-lead, positive reply rate, booked meeting rate, qualified opportunity movement, pipeline created, win rate). Name the owner and write the rollback rule.
2. **After the readback date:** pull the same metric for both windows from the same sources.
3. **Separate confounders:** owner or rep changes, list quality and source mix, campaign changes, seasonality, attribution gaps, sample size.
4. **Decide:** promote, keep testing, roll back, or mark unproven. Record the change, sources, windows, winning metric, caveats and rollback rule next to the process document.

## Verification

- Scripts run: `python3 scripts/pipeline_analyzer.py --sample`, `python3 scripts/forecast_accuracy_tracker.py --sample`, and both on the files in `assets/`.
- Design mode: every lifecycle stage has entry and exit criteria and an owner; the MQL rule requires both fit and engagement; the scoring threshold was back-tested on closed-won and closed-lost history and the result is written down; every routing branch ends in an owner or a queue with an SLA; every SLA has an escalation step; every rejection path has a reason code.
- Analysis mode: analyzer totals match the source system (state the comparison); the data quality section is empty or each item has an action; forecast periods all have actuals.
- Every change shipped has a readback entry with baseline window, candidate window, primary metric and rollback rule.
- No bulk CRM edit, merge or live automation was applied without the user's explicit approval.

## Pitfalls

- **Fit-only or engagement-only MQLs.** Both are required; otherwise sales rejects and stops trusting MQLs.
- **Downloads as intent.** Content consumption is research; weight pricing, demo, comparison and product-usage signals higher.
- **Set and forget scoring.** Acceptance rate below 30%, rising MQL volume without revenue, or a product change means recalibrate.
- **No fallback owner.** Unassigned leads go cold within hours.
- **Snapshot conversion read as cohort conversion.** The analyzer's stage conversion is a proxy; use stage history for true rates and segment by motion.
- **Win rate without losses.** Exports that omit closed-lost inflate win rate and velocity.
- **Quota period mismatch.** Annual quota against one quarter's pipeline (or the reverse) makes coverage meaningless; use the per-quarter view.
- **Forecast vs target.** MAPE compares forecast with actuals, never with the target.
- **Silently ignored filters.** Some CRM APIs ignore unknown filter fields, or drop a display name passed where an ID is expected, and return everything with a success status. Resolve names to IDs, compare filtered and unfiltered counts, and page through results to completion.
- **Changing several things at once.** Then the readback cannot attribute the effect; change one lever per window where possible.
- **Destructive cleanup.** Merges and archives lose data; export first and apply in batches.

## Requirements

- `python3` (standard library only) for both scripts.
- Optional: a CRM export (CSV converted to the JSON schema) or a CRM connector for reading data. Writing to a CRM requires the user's approval for each change set. No paid service is required.

## References

- [references/lifecycle-and-sla.md](references/lifecycle-and-sla.md): stage templates, MQL criteria by motion, SLA tables, rejection codes, recycling, closed-lost revival scoring, ICP learning.
- [references/lead-scoring.md](references/lead-scoring.md): fit, engagement with decay, negative scoring, example models, threshold calibration.
- [references/routing-rules.md](references/routing-rules.md): decision trees, assignment methods, territory and named-account routing, speed-to-lead escalation.
- [references/pipeline-and-forecast.md](references/pipeline-and-forecast.md): stage exit criteria, hygiene, cleanup, risk indicators, cadence, benchmarks, metric definitions.
- [references/automation-recipes.md](references/automation-recipes.md): platform-neutral workflow recipes, data hygiene, sheet-as-CRM, API filter pitfalls.
- Assets: [pipeline_review_template.md](assets/pipeline_review_template.md), [forecast_report_template.md](assets/forecast_report_template.md), [sample_pipeline.json](assets/sample_pipeline.json), [sample_forecast.json](assets/sample_forecast.json).
