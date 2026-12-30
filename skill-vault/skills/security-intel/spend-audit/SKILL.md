---
name: spend-audit
description: "Use to audit the cost side: categorize spend by what was bought, Pareto and YoY growth, SaaS subscription sprawl, purchasing cycle bottlenecks, renewal clustering, supplier consolidation. TR: harcama denetimi, gider analizi, abonelik yığılması, tedarikçi konsolidasyonu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Spend audit

Decide what to buy, from whom and on what cadence: categorize spend by what was bought, find the classes that drive cost and growth, locate purchasing bottlenecks, and produce a consolidation plan that nets out switching cost and refuses to single-source a critical category without a contingency plan.

## When to use

- Annual or quarterly subscription (SaaS) audit, or a class-level spend review.
- "Software spend is up 40% this year; which classes drove it?" Pareto by class, not by supplier.
- Suspected duplicate-function tools (several monitoring, expense or email tools) that need a defensible consolidation plan.
- Approval limits need tightening and you need cycle-time data per category to justify it.
- After a merger: two supplier bases and taxonomies to merge and deduplicate.
- Renewals pile up in the same months and negotiations keep ending in auto-renewal.

## When not to use

- Scoring an existing supplier's performance, SLA, service credits or third-party risk: use `vendor-risk-review`.
- Reviewing or redlining one contract's terms: use `contract-review`.
- Monthly cash close, budget vs actual, runway: use the `/cash-close` command.
- A go/no-go on one purchase or investment (ROI, NPV, lease vs buy): use `capital-allocation`.
- Choosing which tool or vendor to adopt on technical criteria: use `technology-evaluator`.
- Electricity and gas buying: use `energy-procurement`.
- Paid ad budget allocation: use `paid-media-ops`.

## Requirements

- Python 3.9+ standard library only. Scripts live in `scripts/` next to this file; run them from this skill's folder.
- Spend exports (accounts payable, card, reimbursement, subscription tool) in the user's hands. No paid service needed.

## Steps

1. **Set the frame.** Ask, one at a time, and record the answers; do not open the scripts until 1-4 are answered:
   1. Is there an existing class taxonomy, or is spend filed by supplier name? (Recommended: classify by what was bought.)
   2. Which 3 of the top 10 classes grew most this year, and why? If nobody can name them, that is the first finding.
   3. For each duplicate-function cluster, what is the switching cost, and does it exceed the saving?
   4. For any tier-1 class you would reduce to one supplier, what is the 72-hour break-glass plan if that supplier disappears?
   5. What share of spend goes through purchase orders vs card and reimbursement? Where is the spend that bypasses approved suppliers?
   6. How many of the top 20 contracts renew in the same calendar month? Is there a renewal calendar?
   7. What is the approval limit for net-new subscriptions, and who owns the long tail below it?
2. **Intake.** Have the user fill `assets/spend_intake_template.md` (about 20 minutes). It yields `spend.json`, `suppliers.json` and optionally `pos.json`. Keep raw exports out of shared repositories. One currency per file.
3. **Categorize and find the Pareto.**
   `python3 scripts/spend_categorizer.py --input spend.json --profile <profile> --output categorized.md`
   Profiles: `tech-startup`, `scaleup`, `enterprise`, `services`, `manufacturing` (they break ties between matching classes). Add the user's own vocabulary with `--map my_keywords.json`. The report gives the Pareto (top fifth of classes and their share), all classes ranked, YoY growth (marked partial when some prior-year amounts are missing, new spend listed separately), long-tail classes (3+ suppliers under `--small-threshold`, default 5000), and which items matched on supplier name only. Resolve every `Uncategorized` and supplier-only line with the user before moving on.
4. **Purchasing cycle (if PO dates exist).**
   `python3 scripts/purchasing_cycle_analyzer.py --input pos.json --output cycle.md`
   Per category: request-to-approval, request-to-PO and PO-to-pay medians and P90, approver hops. A category whose request-to-PO median exceeds 2x the cross-category median (`--factor`) is the bottleneck; fewer than 3 records is marked low confidence. Improve the constraint before anything else.
5. **Consolidation plan.** Copy class names from step 3 into `suppliers.json`, then:
   `python3 scripts/supplier_consolidation.py --input suppliers.json --profile <profile> --output consolidation_plan.md`
   For each class with 2+ suppliers it proposes a survivor (highest-spend tier-1 member, otherwise the most integrated), nets the saving (spend removed - absorption cost at the survivor - migration cost), shows migration payback, and labels it:

   | Flag | Meaning | Action |
   |---|---|---|
   | `OK` | net year-1 saving at or above `--min-net` (default 10000) | recommend, with the offboarding checklist |
   | `TIER1_NO_BREAKGLASS` | tier-1 member or profile tier-1 class, survivor has no documented contingency | do not consolidate; write and test the 72-hour plan, rerun |
   | `LOW_SAVINGS` | positive but below the bar | defer to the next renewal |
   | `NO_SAVINGS` | absorption cost eats the saving | keep or renegotiate |

   It also lists months with 3+ renewals (`--renewal-threshold`) and a renewal calendar.
6. **Synthesize the review** (one page):
   - top 5 classes driving YoY growth;
   - top 3 bottleneck categories;
   - top 5 consolidation opportunities with net saving, payback and flag;
   - every renewal cluster with a de-clustering plan (term lengths at next renewal, one competing quote before any large renewal);
   - tier-1 single-source exposures that need a break-glass plan before anything else;
   - long-tail owner and approval-limit recommendation; review cadence (quarterly for tier-1/2, annual for tier-3).
   State every assumption the user supplied (tiers, switching and absorption costs). The output is input to a human decision, not the decision.

## Verification

- `python3 -m unittest discover -s tests -v` passes (from this skill's folder).
- Category totals in `categorized.md` add up to the input total; no `Uncategorized` or supplier-only line is left unexplained.
- Every recommended cluster has a switching cost for each offboarded supplier and a non-zero absorption estimate or an explicit "no extra cost" confirmation from the user.
- No tier-1 class is recommended for single-sourcing without `break_glass_documented: true` on the survivor.
- Each renewal cluster in the plan has an owner and a date to act before the first renewal in that month.

## Pitfalls

- Categorizing by supplier name: one supplier, several classes. Fill `description` and `category_hint`.
- Treating tier as a spend ranking: tier-1 means operations stop without the supplier, and only the user can judge it.
- Leaving `absorption_cost_estimate` at 0: the survivor rarely absorbs extra seats or usage for free.
- Comparing price only: the cheap tool that does not integrate costs more after the rebuild.
- Mixing currencies or months with annual figures: convert and annualize before running.
- Annual-only review: subscriptions renew continuously; review tier-1/2 quarterly.
- Forgetting card and reimbursement exports: that is where unowned subscriptions live.

## References

- `assets/spend_intake_template.md`: input schemas, field guide, run commands, pre-run checks.
- `references/procurement-anti-patterns.md`: ten failure patterns and how the scripts guard against them.
- `references/spend-principles.md`: category architecture, Pareto, rationalization, cycle time and subscription principles.
