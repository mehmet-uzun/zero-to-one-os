---
name: ops-flow-capacity
description: "Queue-based ops team flow and capacity: process mapping, bottleneck, cycle time, wait/rework rate, utilization, SLA risk, headcount plan; launch-day ops plan (suppliers, rota, permits, risk register). TR: süreç haritası, darboğaz, ekip kapasitesi, SLA riski, ilk gün operasyonu, ruhsat."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Ops Flow and Capacity

One diagnostic chain for teams that work a queue (support, customer success, business ops, internal IT, finance ops): map the process, name the single constraint, then size the team around it with queueing math. Order matters: find the constraint first, add capacity second. Hiring around the wrong constraint wastes the hires.

Paths (`scripts/...`, `references/...`, `assets/...`) are relative to the directory containing this SKILL.md. All scripts are Python 3 standard library only, take `--input <json>`, `--sample`, `--help`, and make no network or exec calls.

## When to use

- "SLA is slipping: is it process, capacity or a bottleneck?"
- A process is too slow and nobody can name the stage that matters.
- Sizing a queue-based team, building a headcount plan or defending a headcount ask.
- Utilization is sustained above 80%, or the team is growing more than 50% in 12 months.
- A new business, shop or service is about to open and needs a day-one operations plan: daily cycle, suppliers, rota, routines, tools, licences and permits, risk register, with the running costs written back into the unit-economics inputs (see "Launch-day ops").

## When not to use

- Project-style work that is not queued (use project planning).
- Strategic multi-year workforce planning or org design (this covers 0-12 months).
- Engineering throughput as such. For a software delivery pipeline use the optional profile in `references/delivery-pipeline-profile.md`; the same constraint logic applies.
- Individual deal or vendor decisions.
- Building the launch numbers themselves (price, contribution, break-even, payback): use the launch unit-economics method; launch-day ops only feeds it cost lines. Customs duty and landed-cost calculation: use the customs method.

## Steps

1. **Lock the lane and ask first, one question at a time, each with a recommended answer.** Check the working directory for existing process maps, ticket exports or capacity files before asking.
   - Do you have measured stage durations for the longest stages, or estimates? Insist on measured data; optimizing an estimated bottleneck usually attacks the wrong constraint.
   - Map the current process (as-is), not the intended one. To-be comes after the constraint is named.
   - Where do handoffs happen and how long does each wait? Log median wait per handoff.
   - What is the batch size at each stage? Batching adds roughly half the batch interval to every item's wait.
   - What is the rework rate per stage? Rework loops belong in the map.
   If the user has only averages for demand, stop and pull the distribution (daily volume, at least 90 days) before sizing.
2. **Intake the process** as JSON (template in `assets/process.sample.json`): per stage `name`, `owner`, `type` (`value-add`, `wait`, `rework`), `duration_minutes_p50`, `duration_minutes_p90`; optional `wip`. Stage type must be honest: a stage where nobody is working the item is `wait`, whoever "owns" it.
3. **Map**: `python3 scripts/process_documenter.py --input p.json` prints a swim-lane by owner so handoffs show up. `--format json` gives a normalized artifact.
4. **Measure**: `python3 scripts/cycle_time_analyzer.py --input p.json --profile saas` gives total P50/P90, value-add ratio, wait and rework ratio, and a Little's Law throughput estimate (WIP / cycle time). Value-add bands (saas profile): above 25% healthy, 10-25% typical, below 10% waste-heavy. Profiles: `saas`, `services`, `manufacturing`, `healthcare`.
5. **Name the constraint**: `python3 scripts/bottleneck_detector.py --input p.json --profile saas`. Three deterministic rules: R1 a stage P50 above 2x the mean of value-add stages (profile multiplier), R2 wait share above 40% of total, R3 rework share above 15%. Output is ranked CRITICAL, HIGH, MEDIUM with hypothesis and one action each.
6. **Recommend one intervention on the constraint only.** Subordinate everything else to it. Do not optimize a non-constraint stage, and do not add people to a wait-bound process: remove the handoff, parallelize the approval, cap WIP upstream, or fix defects at the earliest stage that can detect them.
7. **Size capacity** (only when the constraint is capacity, not wait or rework). Pull P50/P90/P99 daily demand, average handle time (AHT), SLA target, current FTE, shrinkage. Template: `assets/capacity_brief_template.md`.
   `python3 scripts/capacity_modeler.py --input c.json --profile support` runs Erlang-C against P90 demand at 70/80/90% utilization and reports raw and shrinkage-loaded FTE, P(SLA breach) at P50/P90/P99, headroom and a SAFE/WATCH/AT_RISK/CRITICAL band. Size at the 80% row. Profiles: `support`, `cx`, `bizops`, `finance-ops`, `it-ops`.
8. **Check load balance**: `python3 scripts/utilization_analyzer.py --input team.json`. Red above 85% sustained, amber 70-85, green 40-70, blue under 40. Team verdict HEALTHY, SQUEEZED, OVERLOADED (more than 30% red) or UNBALANCED (spread above 30 points). Fix UNBALANCED before hiring.
9. **Sequence hiring**: `python3 scripts/hiring_sequencer.py --input h.json --profile support`. Front-loads hires (35/30/20/15% by quarter), applies a linear 50% to 100% ramp, compounds attrition into replacement hires, honors a max hires per quarter, and moves one IC slot to a manager hire when span of control passes 7.
10. **Walk the forcing questions** in `references/capacity-forcing-questions.md` one at a time and write the answers down. The plan is only as defensible as those answers.
11. When the input is heavy (ticket dump, process interviews), process it in a forked or separate context and return a digest of at most 200 words: what was analyzed, top 3 findings, top 3 actions with owners, artifact paths, one challenge to the user. Chaining into a second analysis needs explicit user confirmation.

## Launch-day ops

For a business before opening (any type: walk-in service, online goods, made to order, B2B service, software with a support desk), follow `references/launch-day-ops.md`. In the founder chain it runs in stage `go` and reads `founder/<slug>/idea.md`, `offer.md` and `numbers.json`; it writes `founder/<slug>/ops.md`.

1. Daily cycle as numbered steps with owners and times, customer-visible steps marked. Any step with a queue goes through Steps 2 to 9 above.
2. Suppliers: 2 or 3 real options per cost input with price or "quote needed", minimum order, lead time, payment terms, currency and source link. Imported items: landed cost from the customs and landed-cost method (`anthropic-skills:gumruk-maliyet` when installed; classification and import controls through the trade-compliance method).
3. People: rota for the planned volume and for month one, wage and employer-cost assumptions with sources, flagged for the accountant.
4. One-page routines: opening, core service or fulfilment, complaint, closing, weekly reorder.
5. Smallest tool stack with published prices and the date read.
6. Licences, permits and insurance checklist with official pages and a status per row. TR rows carry "yetkili kurumla teyit" (confirm with the authority or a professional); never legal advice.
7. Risk register: ten risks, likelihood x impact (1 to 3), early signal, plan, owner.
8. Feedback: write cost and capacity findings into the unit-economics input file (variable, fixed_monthly, startup, capacity_per_day, ramp_per_day, days_per_month, fx) using the mapping table in the reference and the line shape in `assets/ops-costs.template.json`, log old and new values in `ops.md`, rerun the unit-economics script and the plan compiler, and quote before and after from the two runs.

No invented supplier, price, wage or fee: unknowns are "quote needed" or "to confirm" in the open questions.

## Verification

- Each reported number comes from a script run on the user's data, not from judgment. Sample data is never presented as the user's result.
- The named constraint is a measured stage with queue-time data behind it.
- Demand is a distribution (P50, P90, P99), shrinkage and attrition are explicit, and ramp is not treated as instant.
- Quote the 80% sizing row, the P(breach) at P90 and P99, the risk band and the quarter in which the manager trigger fires.
- Smoke test: `python3 scripts/capacity_modeler.py --sample` prints a CRITICAL band for the built-in 12-FTE team.
- Launch-day ops: every supplier and tool price has a link or "quote needed", every permit row has an official page and a status, every changed cost appears in the `ops.md` cost-changes table, and the before and after figures come from two unit-economics runs.

## Pitfalls

- Planning to 100% utilization: wait grows like U/(1-U), a multiplier of 4 at 80%, 9 at 90%, 19 at 95%.
- Sizing to P50 demand only, or to P99 (overstaffs by a third or more). P90 is the operating point; P99 needs a written surge plan (overflow tier, contracted capacity, or a stated SLA degradation).
- No shrinkage adjustment: 8 paid hours are about 5.5 to 6 productive hours.
- Net hires only: at 30% attrition a 20-person team loses about 6 people a year; the replacement hires are part of the plan.
- Mislabeling wait as value-add makes every process look healthy.
- Mapping the target process instead of the actual one; instrument the process first if no stage data exists.
- Mapping many processes at once. There is one binding constraint at a time.
- Multi-channel work modeled as a sum of single-channel Erlang-C: blended agents are less productive; use the multi-channel profile and add a premium.
- Re-baseline AHT every quarter; it drifts as easy tickets get deflected.
- Erlang-C assumes one service class and a stationary demand within the quarter. Model hard priority tiers as separate queues; rerun after a launch, M&A or regulatory step change.

## References

- `references/flow-and-queueing-canon.md`: process-mapping rules, value-stream and wait logic, Erlang-C, Little's Law, VUT, ramp, attrition and span of control.
- `references/capacity-forcing-questions.md`: the seven questions with recommended answers.
- `references/delivery-pipeline-profile.md`: optional software delivery profile (stage split, per-stage fixes).
- `references/launch-day-ops.md`: launch-day ops profile (daily cycle, suppliers, rota, routines, tools, permit checklist with TR items, risk register, feedback table to `numbers.json` inputs, `ops.md` structure).
- `assets/capacity_brief_template.md`, `assets/process.sample.json`, `assets/ops-costs.template.json`: input templates.
