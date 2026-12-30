# Model review inputs: extraction, sufficiency and plausibility

Before grading a model, turn the source (spreadsheet, deck, or the founder's answers) into one figures object, then run `scripts/review_checks.py`. Wrong extraction ruins every later step, so this file comes first.

## Contents
- [Figures to extract](#figures-to-extract)
- [Extraction pitfalls](#extraction-pitfalls)
- [Data sufficiency gate](#data-sufficiency-gate)
- [Implausibility guards](#implausibility-guards)
- [Running the checks](#running-the-checks)

## Figures to extract

Ratios are fractions (0.72, not 72). Money in the model's own currency, monthly unless named otherwise.

| Field | Meaning |
|---|---|
| `cash` | Cash and equivalents at the balance date |
| `monthly_net_burn` | Cash consumed per month, positive when consuming |
| `gross_margin` | Gross profit / revenue |
| `mrr` | Recognised recurring revenue per month (net revenue run-rate for payment businesses) |
| `growth_rate_monthly` | Compound monthly growth of `mrr`, already net of churn |
| `cac` | Fully loaded acquisition cost per new customer |
| `customers`, `arpu_monthly`, `grr` | Paying customers, revenue per customer per month, gross revenue retention |
| `gmv`, `take_rate` | Marketplace volume and the share kept as revenue |
| `unit_cost`, `asp` | Hardware unit cost and average selling price |
| `subscribers` | Consumer subscription base |
| `monthly_revenue` | Recognised revenue per month for project, services, retail and other models |
| `monthly_expenses_extracted` | Sum of every expense line you extracted, per month |

Record for each figure where it came from (sheet and cell, slide, or "founder said"). A figure with no source is not used to grade.

## Extraction pitfalls

1. **Units.** Look for `(000)`, `in thousands`, `K`, `M`, `bin TL`, `milyon` in headers and on any settings tab before reading a number. Multiply money by the stated factor; never scale counts or percentages. Cross-check: monthly burn for a team of six is in the tens of thousands of USD (or the hundreds of thousands of TRY), not tens or hundreds.
2. **Company name.** Take it from the model's settings or cover tab, not from the file name, which is often a template name.
3. **Payroll is spread out.** Sum payroll across every department (R&D, sales and marketing, G&A, cost of revenue), not the first payroll row found. Use the model's own amounts; never substitute a typical salary.
4. **Collections are not revenue.** Annual contracts and milestone billing produce lumpy cash. Use recognised revenue for MRR and growth; use collections only for cash flow. With collections only, divide annual contract value by 12, mark the figure estimated and leave growth empty.
5. **Expense coverage.** Extracted expenses should be close to burn plus revenue. Under half means a category was missed: travel, commissions, contractors, rent, software.
6. **Named metric tabs.** Read CAC, LTV and margin tabs when they exist instead of rebuilding the metric.
7. **Actuals beat forecast.** For current cash, MRR, customers and burn use the actuals tab; forecast tabs only for forward assumptions. Note any gap between them.
8. **Lumpy growth.** Do not take growth from two adjacent months. Use the compound rate over the last 3 or 6 months: `(latest / earlier) ^ (1 / months) - 1`. Too short or too noisy: leave it empty.
9. **Currency.** Keep the model's own currency (`TRY` or `USD` in this library) and record any FX rate the model states with its date. Do not convert some figures and not others. A TRY model needs its inflation and FX path stated; see [turkey-guidance.md](turkey-guidance.md).
10. **Margin on cost is markup.** "30% on cost" is a markup; margin on revenue = markup / (1 + markup), about 23%.
11. **KDV inside prices.** Turkish B2C prices usually include KDV. Revenue is the net price: gross / (1 + rate). Collected KDV is not revenue.

## Data sufficiency gate

Critical figures: always `cash`, `monthly_net_burn`, `gross_margin`, plus by sector:

| Sector | Also needed |
|---|---|
| saas, ai-native, usage-based, transactional | `mrr`, `growth_rate_monthly`, `cac` |
| marketplace | `gmv` or `take_rate`, `growth_rate_monthly` |
| hardware, hardware-subscription | `unit_cost`, `asp`, `growth_rate_monthly` |
| consumer-subscription | `mrr` or `subscribers`, `growth_rate_monthly`, `cac` |
| retail | `monthly_revenue`, `growth_rate_monthly` |
| project, services, other | `monthly_revenue` |

Three or more missing after a real search of the source:

- With the founder in the conversation: list the missing figures and ask for them, even as rough numbers. Mark answers "founder-provided" and the review "mixed confidence".
- Without the founder (file passed in, batch run): take the qualitative path. Grade the checklist; report unit economics and runway as "not computed: insufficient data".
- Never estimate a missing figure to clear the gate.

## Implausibility guards

`scripts/review_checks.py` raises these flags. Each one is a question for the founder or a re-read of the source, never a silent correction.

| Code | Fires when | Usual cause |
|---|---|---|
| `PERCENT_AS_WHOLE_NUMBER` | margin, growth or take rate is 1 or more (GRR 2 or more) | 72 typed for 72% |
| `ARPU_ABOVE_MRR` | ARPU is not below total MRR with several customers | Aggregate revenue read as per-customer |
| `GROWTH_TOO_HIGH` | monthly growth 50% or more | Two lumpy months, or a typo |
| `GROWTH_ZERO_PLACEHOLDER` | growth exactly 0 with revenue and customers | Template default left in place |
| `BURN_VS_REVENUE` | net burn above 20x revenue at seed, 10x from series A | Revenue annual, or burn in wrong units |
| `GRR_ABOVE_ONE` | GRR between 1 and 2 | Net retention entered as gross |
| `BURN_MULTIPLE_EXTREME` | net burn / (MRR x growth x 12) above 10 | Burn, MRR or growth misread |
| `EXPENSE_COVERAGE_LOW` | extracted expenses under half of burn plus revenue | A cost category missed |
| `CASH_ZERO` | cash exactly 0 at seed or later | Blank cell read as zero |
| `SCALE_SUSPECT` | net burn per head under 1,000 USD or 25,000 TRY a month (as_of 2026-10, review yearly) | Model in thousands |

After the flags are cleared or explained, compute runway and unit economics. Runway is reported twice: projected (with growth) and static (cash / today's net burn). A model that is "default alive" only because costs are held flat while revenue grows is not default alive; say which.

## Running the checks

```bash
D=<directory of this skill>
python3 "$D/scripts/review_checks.py" --example > review.json   # edit profile, figures, checklist statuses
python3 "$D/scripts/review_checks.py" --input review.json        # text summary
python3 "$D/scripts/review_checks.py" --input review.json --json # for the report
```

The output has three parts: the sufficiency gate, the flags, and the checklist score with gated items set to `na` and unassessed items listed.
