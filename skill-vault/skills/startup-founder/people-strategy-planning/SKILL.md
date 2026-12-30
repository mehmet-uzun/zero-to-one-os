---
name: people-strategy-planning
description: "Employer-side people strategy with numbers: headcount plan and hiring budget, fully loaded cost, comp bands, compa-ratio, pay equity, equity pool, org design, spans and layers, retention, calibration. Kadro planı, ücret bandı, ücret eşitliği, org tasarımı, İK metrikleri."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# People strategy and planning

Turn business goals into a costed headcount plan, a defensible pay structure and an org design that fits the stage, with every number computed by a script or a shown formula and every finding labeled verified, medium or assumed.

## When to use

- "Build a hiring plan", headcount plan for next year, hiring budget, cost of a hire vs. not hiring, ramp and time-to-fill planning.
- Setting up or refreshing salary bands, comp philosophy, compa-ratio audit, merit and promotion budgets, counter-offer policy.
- Pay equity screening and the audit method behind it.
- Option pool sizing, refresh programs, what a grant is worth per year.
- Org design: spans of control, when to add a layer, functional vs. product structure, title inflation, career ladders, reorg process.
- "We are losing people": retention analysis, stay and exit interview patterns, regrettable attrition.
- Designing the performance cadence and running calibration.
- The people section of a board or investor update (headcount, attrition, hiring velocity, engagement, risks).

## When not to use

- Writing a job description, interview kit, onboarding 30/60/90 plan, leave policy, PIP or investigation template: `hr-operations-partner`.
- Preparing or holding a performance, feedback or conflict conversation: `difficult-conversations-feedback`.
- Capacity and headcount for a queue-based operations team from throughput and service levels: `ops-flow-capacity`.
- Three-statement models, cap tables and round dilution: `financial-modeling`. Investment cases such as hire vs. automate: `capital-allocation`.
- OKR cascade, operating cadence, values and culture programs, change management: `company-operating-system`. Reorg or layoff announcement package: `internal-comms`.
- Lawful basis, records of processing or data subject requests for employee data: `privacy-compliance`.
- Candidate-side offer comparison or negotiation: `job-offer-decision`.

## Requirements

- `python3` 3.8+ standard library only for `scripts/hiring_plan_modeler.py` and `scripts/comp_benchmarker.py`; both are optional, offline and free.
- Market data (salary percentiles, payroll tax and benefit costs) comes from the user. A paid salary survey is optional, never required.
- A roster with salaries and group attributes is personal data, often special-category: process it locally with the script, never paste it into a third-party service, and share only aggregates.

## Steps

1. **Load context.** If the project has a company or people context file, read it (optional). Establish stage, current headcount, current and target revenue, locations and currency, comp philosophy (target percentile), the goal behind the request and the decision the user must make. Ask one grouped question for gaps; do not stall on them.

2. **Pick the mode and its artifact.**

   | Request | You produce |
   |---|---|
   | "Build a hiring plan" | Headcount plan with roles, start quarters, business cases, fully loaded cost, ramp, budget by year, risks |
   | "Set up comp bands" | Comp philosophy, level framework, bands with sources and dates, compa-ratio audit, budgets |
   | "Is our pay fair?" | Pay equity screen, regression plan, remediation cost and timeline |
   | "Design our org" | Current map, 2-3 options with span and coordination impact, transition and communication sequence |
   | "We're losing people" | Retention analysis: regrettable attrition, exit themes by manager, risk list, interventions with owners |
   | "Set up performance reviews" | Cadence, calibration process, rating guide ranges, link to merit matrix |
   | "People section for the board" | Headcount, attrition, hiring velocity, engagement, top risks |

3. **Headcount plan.** Every hire needs a written business case: what revenue or risk does it address, and what happens if it stays open 30+ days? Build `plan.json` (template: `python3 scripts/hiring_plan_modeler.py --export-template`), then:
   ```bash
   python3 scripts/hiring_plan_modeler.py --config plan.json            # report
   python3 scripts/hiring_plan_modeler.py --config plan.json --json     # for checking numbers
   ```
   It computes fully loaded run rate (comp + employer payroll tax + overhead), cash first-year cost (+ agency fees), the ramp productivity gap (economic, not extra cash), headcount budget per year by start quarter, and flags growth pace, quarter concentration, revenue-per-employee drop, low-priority spend, missing business cases and agency-fee exposure. Fully loaded cost, contractor comparison, hiring timelines and the budget formula: [references/ekip-kurgusu.md](references/ekip-kurgusu.md).

4. **Comp bands and audit.** Settle the five philosophy decisions, define levels, build bands from dated market data, then place people:
   ```bash
   python3 scripts/comp_benchmarker.py --config roster.json             # band fit, compa-ratio, flags
   python3 scripts/comp_benchmarker.py --config roster.json --json
   ```
   Flags: below band minimum (critical), compa-ratio < 0.88 (high) or < 0.93 (medium), above band maximum, high performer below 0.95, no raise in 18+ months, equity nearly vested without refresh. Use the merit matrix and keep merit, market adjustment and promotion budgets separate. Detail: [references/comp_frameworks.md](references/comp_frameworks.md).

5. **Pay equity.** The script's group screen (average compa-ratio vs. the largest disclosed group, groups under 5 not interpreted) is a screen only. Confirm with a regression controlling for level, function, location, tenure and performance; remediate unexplained gaps in the same cycle. Collect group attributes only where lawful.

6. **Equity.** Size the pool from the hiring plan's grants for the next 18-24 months, show the pre-money pool effect on founders, plan refreshes before vesting runs out. Pool and dilution example: [references/ekip-kurgusu.md](references/ekip-kurgusu.md); grant ranges and refresh models: [references/comp_frameworks.md](references/comp_frameworks.md).

7. **Org design.** Check spans against the benchmarks, apply the layer triggers and the rule of 7, choose functional vs. product structure, enforce title rules, draft a three-level career ladder. For a reorg follow the diagnose, design, decide, communicate sequence: individuals first, managers second, everyone third. Detail: [references/org_design.md](references/org_design.md).

8. **Retention and performance.** Rank drivers (manager quality first), run stay interviews, group exit themes by manager, design the cadence (weekly 1:1, monthly check-in, quarterly review, annual calibration). Calibration distribution is a guide range, not a quota: no forced distribution. Detail: [references/people_strategy.md](references/people_strategy.md).

9. **Apply empathy and data.** Every people decision must pass both tests: is it fair to the person, and is it supported by the data? State the human impact first, then the numbers.

10. **Write the output** in this order:
    - **Bottom line:** the answer in one or two sentences.
    - **What:** findings, each labeled `[verified]` (computed from user data or a cited source), `[medium]` (benchmark or partial data) or `[assumed]` (default or estimate).
    - **Why:** the reasoning and the numbers behind it.
    - **How to act:** steps with owners and dates.
    - **Your decision:** the choices the user must make, with the trade-off of each.
    Route budget approval to finance (financial-modeling, capital-allocation) and goal alignment to the strategy cluster (company-operating-system).

## Key questions to ask

- Which roles block revenue if unfilled for 30+ days?
- What is regrettable attrition, and who left that we wish had stayed?
- Are managers our retention asset or our attrition cause?
- Can a new hire explain their career path for the next 12 months?
- Where do we pay below P50, and who is a flight risk because of it?
- What does this hire cost compared with not hiring?

## People metrics (guide targets)

| Category | Metric | Target |
|---|---|---|
| Talent | Time to fill (IC roles) | < 45 days |
| Talent | Offer acceptance rate | > 85% |
| Talent | 90-day voluntary turnover | < 5% |
| Retention | Regrettable attrition (annual) | < 10% |
| Retention | Employee recommendation score | > 30 |
| Performance | Manager effectiveness score | > 3.8 / 5 |
| Comp | Employees within band | > 90% |
| Comp | Average compa-ratio | 0.95-1.05 |
| Org | Span of control, managers of ICs | 6-10 |
| Org | Span of control, managers of managers | 4-7 |

Measure the employee recommendation score quarterly and act on results within 30 days, or do not ask.

## Red flags

- Attrition spikes and exit interviews keep naming the same manager.
- Comp bands not refreshed in 18+ months.
- No career ladder: top performers leave around month 18.
- Hiring without a written business case or job scorecard.
- Reviews once a year with no mid-year check-in.
- Equity refreshes only for executives, not for high performers.
- Time to fill above 90 days for critical roles.
- Employee recommendation score below 0: something is structurally broken.
- More than three layers between an IC and the chief executive below 50 people.

## Proactive triggers

Raise these without being asked when the context shows them:
- A key person nearly vested with no refresh: retention risk, act now.
- A hiring plan without comp bands: the company will overpay or lose candidates.
- A team past 30 people with no manager layer: org strain is coming.
- No performance review cycle: underperformers hide, top performers leave.
- Regrettable attrition above 10%: exit-interview every leaver and find the pattern.

## Verification

- Every cost, compa-ratio and budget figure traces to script output (`--json`) or a formula shown in the answer; nothing computed by hand without the formula.
- Market data lines name the source type and date; anything not from the user's data is labeled `[medium]` or `[assumed]`.
- The plan lists every default the script applied (its "assumptions" block) and says how each biases the result (for example payroll tax 0% understates cost).
- Pay equity statements say whether they come from the screen or a regression, and small groups are not interpreted.
- Calibration guidance is presented as guide ranges with "no forced distribution".
- Re-run the bundled tests after editing a script: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

- **Salary numbers from another market or year.** Bands, payroll taxes and benefit costs are local; take them from the user's data and date them.
- **Ramp cost counted as extra cash.** Salary during ramp is already in the budget; the productivity gap is an economic cost.
- **Funding promotions from the merit pool** forces a choice between rewarding performance and recognizing a level change.
- **Forced distribution.** Using the guide ranges as quotas pushes good teams' ratings down and invites unfair outcomes.
- **Reading pay equity from tiny groups.** A gap in a group of two is noise; screen, then regress.
- **Reorg to avoid a personnel decision** or to fix culture: use the right tool instead.
- **Uploading the roster** to an external service: keep personal data local, share aggregates.

## References

- [references/comp_frameworks.md](references/comp_frameworks.md): comp philosophy, band construction, compa-ratio, equity instruments and grant ranges, refresh, total comp, merit and promotion process, compa-ratio matrix, pay equity audit.
- [references/org_design.md](references/org_design.md): spans, layer triggers, functional vs. product, title rules and ladders, career ladder build, reorg playbook and communication sequence, founder to professional management.
- [references/people_strategy.md](references/people_strategy.md): hiring by stage, job scorecard, retention drivers, stay and exit interviews, performance cadence and calibration, underperformance steps, remote and hybrid pay philosophy.
- [references/ekip-kurgusu.md](references/ekip-kurgusu.md): team structure and department mix by stage, option pool sizing and pre-money dilution, fully loaded cost, full-time vs. contractor, hiring timeline and ramp buffer, headcount budget formula.
- `scripts/hiring_plan_modeler.py`, `scripts/comp_benchmarker.py` (`--help` for options; `--export-template` prints an input skeleton); tests in `tests/`.
