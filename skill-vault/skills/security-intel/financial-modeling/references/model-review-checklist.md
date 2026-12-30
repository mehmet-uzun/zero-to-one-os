# Model review checklist (46 items)

Use in Review mode to grade a startup financial model the way an investor or lender reads it. Each item is graded `pass`, `warn` or `fail` with a one-line evidence note (sheet and cell, slide, or the founder's words). The gate columns decide applicability; `scripts/review_checks.py` applies them, so grade every item on its merits and let the script set gated items to `na`.

## Contents
- [Scoring](#scoring)
- [Gates](#gates)
- [1. Structure and presentation (S01-S09)](#1-structure-and-presentation-s01-s09)
- [2. Revenue and unit economics (R10-R19)](#2-revenue-and-unit-economics-r10-r19)
- [3. Expenses, cash and runway (C20-C32)](#3-expenses-cash-and-runway-c20-c32)
- [4. Metrics and efficiency (M33-M35)](#4-metrics-and-efficiency-m33-m35)
- [5. Fundraising bridge (B36-B38)](#5-fundraising-bridge-b36-b38)
- [6. Sector specific (X39-X44)](#6-sector-specific-x39-x44)
- [7. Overall (O45-O46)](#7-overall-o45-o46)
- [Writing the review](#writing-the-review)

## Scoring

| Status | Points |
|---|---|
| pass | 1 |
| warn | 0.5 |
| fail | 0 |
| na | left out of the denominator |

Score = points / applicable items x 100. Bands: **strong** 85 and above, **solid** 70-84, **needs work** 50-69, **major revision** below 50. A score with unassessed items is provisional; say so.

The score summarises; it never replaces the top three fixes. A model can score "solid" and still have one fatal item (wrong runway arithmetic, revenue with no drivers). Name fatal items first.

## Gates

| Gate | Applies when |
|---|---|
| Stage `seed+` | stage is seed, series-a, series-b or later |
| Geography or trait list | the company geography, or one of its traits, is in the list (`TR`, `multi-currency`, `multi-entity`, `multi-market`, `grants`) |
| Sector or trait list | the sector, or one of its traits, is in the list |
| Spreadsheet only | the source is a spreadsheet or a partial spreadsheet; not a deck or a conversation |

## 1. Structure and presentation (S01-S09)

All spreadsheet only.

| ID | Item | Pass | Warn | Fail |
|---|---|---|---|---|
| S01 | Inputs live in one assumptions area | Every driver sits on one tab, input cells styled apart from formulas | Inputs spread over tabs but traceable | Hard-coded numbers inside output sheets |
| S02 | Navigable tabs | Summary and supporting detail reachable within minutes | Untidy but usable | Basic figures cannot be found |
| S03 | Actuals vs projections | Clear visual boundary between booked and forecast periods | Boundary unclear in places | Mixed in the same columns without marking |
| S04 | Scenario selector | Base, upside and downside switch the key drivers | One sensitivity only | A single optimistic case |
| S05 | Agrees with the deck | Every headline number ties to the pitch deck | Small differences | Material differences |
| S06 | Version and date | Version, date and author of the last change stated | Some doubt which file is current | Several conflicting versions in circulation |
| S07 | Horizon fits the stage | Monthly detail: pre-seed 12-24 months, seed and series A 24-36 months or more | Shorter than the stage needs | Periods mixed (weekly revenue against monthly cost) |
| S08 | No structural errors | No circular references, `#REF!`, `#DIV/0!` or other error values | Minor errors outside key outputs | Errors or circularity break the outputs |
| S09 | Formatting and signs | Consistent sign convention, grouped categories, units declared | Inconsistent but readable | Cannot be read reliably |

## 2. Revenue and unit economics (R10-R19)

| ID | Item | Gate | Pass | Warn | Fail |
|---|---|---|---|---|---|
| R10 | Revenue built from drivers | | Units x price x frequency, or pipeline stages and win rates | Some drivers, some plugs | A top-line growth curve or a share of the market |
| R11 | Churn explicit | | Non-zero logo or revenue churn modelled | Retention looks too good for the segment | Zero churn for the whole horizon |
| R12 | Pricing logic | | Price points, ramps and discounts written down | Pricing has to be inferred | Price hidden inside revenue |
| R13 | Expansion revenue | | Expansion has a mechanism (seats, usage, upsell rate) | Mentioned, not modelled | Net retention above 100% with nothing driving it |
| R14 | Cost of revenue fits the model | | Hosting and support for software, inference for AI, bill of materials for hardware, network and fraud costs for payments, materials and subcontractors for projects | Margin flat with no basis | Gross margin improves with no stated cause |
| R15 | CAC fully loaded | | Sales and marketing salaries, media, tools and agencies | Some costs missing | Media spend only |
| R16 | CAC payback | | Method stated and the result fits the sales motion | Method unclear | Cannot be computed |
| R17 | LTV/CAC | seed+ | Inputs visible, assumed vs observed marked | Shown with false precision | No unit economics at all |
| R18 | Sales capacity | | Quota, attainment (about 70-75%) and ramp (60-90 days) limit new revenue | Simplified productivity factor | Revenue grows with no sales hires |
| R19 | Conversion rates | | Rates match the market or early data | Optimistic but possible | Not credible (for example half of cold outbound closing) |

## 3. Expenses, cash and runway (C20-C32)

All spreadsheet only.

| ID | Item | Gate | Pass | Warn | Fail |
|---|---|---|---|---|---|
| C20 | Hiring plan drives cost | | Role, start month and cost per hire; payroll is most of operating cost | Headcount listed but not costed | No payroll, or payroll as a share of revenue |
| C21 | Employer burden | | Salaries carry the employer load (rule of thumb 25-35% United States, 30-45% or more in much of Europe; Turkey in [turkey-guidance.md](turkey-guidance.md)) | Part of the load missing | Gross salary only |
| C22 | Working capital | | Receivable, payable and inventory timing reach cash; for project builders progress billing, retentions and deposits | Simplified and disclosed | Ignored in a cash-heavy model |
| C23 | Runway arithmetic | | Runway = cash / net burn, consistent month to month, net burn positive when consuming cash | Small inconsistencies | Missing or wrong (sign errors included) |
| C24 | Runway length | | Pre-seed 18 months or more; seed and series A 24 months or more | 12 months or more but under the stage bar, with a reason | Under 12 months and no plan |
| C25 | Cash-out month | | The month cash reaches zero is stated | Can be derived but is not shown | Cannot be derived |
| C26 | Step costs | | New hires, office moves, infrastructure tiers appear at their thresholds | Some missing | Costs flat while revenue multiplies |
| C27 | Cost follows revenue | | Cost growth broadly in line with revenue growth | Some disconnect | Revenue up tenfold with the same team |
| C28 | FX and inflation | `multi-currency`, `TR` | Exchange rate and inflation paths stated; costs and prices tested at +/-10-15% | One static rate | No FX or inflation view despite material foreign-currency cost or a high-inflation currency |
| C29 | Entity solvency | `multi-entity` | Each entity keeps cash at or above zero; intercompany transfers dated | Consolidated view only, disclosed | A subsidiary cannot meet payroll |
| C30 | Turkish employment costs | `TR` | SGK employer share, unemployment premium, severance (kıdem) provision and any incentive itemised per role | One generic burden rate | Employer costs missing |
| C31 | Grants and incentives | `TR`, `grants` | Grant inflows dated after the spending they reimburse, approval assumptions stated, conditions and repayable parts shown | Grants mentioned, not modelled | Grant cash counted before approval or as revenue |
| C32 | KDV cash timing | `TR` | Output and input KDV, carried-forward (devreden) KDV and refund timing reach cash; current rate used | Simplified | KDV ignored where it creates a cash trough |

## 4. Metrics and efficiency (M33-M35)

| ID | Item | Gate | Pass | Warn | Fail |
|---|---|---|---|---|---|
| M33 | KPI summary | | Recurring revenue (or net revenue and volume for transaction businesses), burn, runway, gross margin, retention, CAC and payback on one summary | KPIs scattered | No KPI view |
| M34 | Burn multiple | seed+ | Net burn / net new ARR computed right and improving; on net revenue for transaction businesses | High but improving, or revenue basis unclear | Worsening with scale, above 3x |
| M35 | Benchmark awareness | | Benchmarks cited as context with a date | Selective benchmarks, or none cited (say which comparison is missing) | Benchmarks used to justify an implausible result |

## 5. Fundraising bridge (B36-B38)

| ID | Item | Gate | Pass | Warn | Fail |
|---|---|---|---|---|---|
| B36 | Raise to milestones | | Raise size, runway it buys, the milestones it reaches and the next round link up | Partial link | Raise amount arbitrary |
| B37 | Next-round milestones | | Specific KPI targets for the next round | Vague goals | No forward plan |
| B38 | Dilution shown | seed+ | Ownership impact of the raise shown (15-25% per round is common) and the arithmetic ties (check with `scripts/cap_table.py`) | Not shown | Dilution arithmetic inconsistent |

## 6. Sector specific (X39-X44)

Software and retail companies match none of these by design. For retail, cover store contribution, fit-out capex and payback, inventory and like-for-like growth in the notes of R and C items instead. For project builders, note backlog conversion, customer concentration and milestone cash against payroll.

| ID | Item | Gate | Pass | Warn | Fail |
|---|---|---|---|---|---|
| X39 | Marketplace | `marketplace` | Acquisition and retention on both sides, GMV and take rate | One side only | Treated as one-sided software |
| X40 | AI inference cost | `ai-native`, `usage-based`, `ai-powered` | Model and compute cost inside gross margin, sensitivity on usage | Weak calibration | Variable AI cost ignored |
| X41 | Hardware or project | `hardware`, `hardware-subscription`, `project` | Milestone plan, capex and working capital; for projects progress billing and backlog conversion | Some milestones | A software-shaped model for a physical business |
| X42 | Usage-based margin | `usage-based` | Cost scales with consumption; fixed and variable fees separated | Simplified | Usage cost ignored |
| X43 | Consumer retention | `consumer-subscription` | Cohort retention and monetisation curves | Aggregate only | No retention view |
| X44 | Deferred revenue | `annual-contracts` | Upfront annual payments recognised over the term | Simplified | Cash booked as revenue |

## 7. Overall (O45-O46)

| ID | Item | Gate | Pass | Warn | Fail |
|---|---|---|---|---|---|
| O45 | Five-minute audit | | One dashboard answers burn and runway, growth, margin and unit economics | Needs hunting | A reader cannot orient |
| O46 | Per-market metrics | `multi-market` | CAC, payback and net retention by major market | Aggregate only, disclosed | No split despite selling in several markets |

## Writing the review

1. Lead with the verdict band, the score, and whether it is provisional.
2. Fatal items first, then the three fixes with the largest effect on what an investor will believe. Each fix names the cell or slide, the problem and the corrected logic.
3. Runway: projected and static (cash / today's net burn) side by side, with the stress scenarios from the scenario-planning library method (`scripts/runway_stress.py`).
4. A short table per category: item, status, evidence.
5. State what was not checked (missing figures from the data sufficiency gate, items left unassessed).

The review grades the model, not the business. Do not present a strong score as evidence that the plan will work.

## Sources and verification (Turkey items)

Checked on 2026-10-21: items C21, C28 and C30-C32 make no Turkish rate or amount claim of their own; they point to [turkey-guidance.md](turkey-guidance.md), which holds the dated values (for example the 23.75% employer SGK total and the 2-point incentive from 2026-01-01) and their sources. This is not legal, tax or accounting advice.
