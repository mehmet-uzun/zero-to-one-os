---
name: capital-allocation
description: "Use for a spend or investment decision: single investment or option comparison with ROI, NPV, IRR, payback; lease vs buy, build vs buy, hire vs automate, household scenarios, skeptical spend plan review. TR: yatırım kararı, kirala mı al mı, geri ödeme süresi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Capital allocation

Show the math behind "should this money go here": state every assumption, run base, upside and a conservative downside, give a clear recommendation and name what could go wrong. The model is input to the decision; the user decides.

## When to use

- One investment: equipment, a hire, software, a new service line, property, a large contract. "Should we buy this?"
- Several options against a fixed budget: "Where should this 150k go?"
- Trade-offs: build vs buy, lease vs buy, hire vs automate vs outsource.
- Household money decisions: buying a home with or without rental income, refinancing, a big purchase (cash vs finance vs lease).
- A skeptical review of a plan that commits meaningful spend (hiring wave, channel budget, multi-year contract, funding decision) before it is approved.

## When not to use

- Specific stocks, funds or trades: this skill never gives personalized securities advice. For research on a listed company use `equity-research`; for a thesis file use `investment-thesis`; for portfolio risk use `market-risk-options`.
- A full three-statement model, company valuation (DCF, comps, LBO) or dilution tables in a spreadsheet: use `financial-modeling`.
- Compound what-if across the whole business (several shocks at once, early-warning triggers): use `scenario-planning`.
- Choosing which tool, library or vendor fits technically: use `technology-evaluator`, then bring its cost streams here for the money math.
- Subscription health and unit economics from actuals: use `saas-unit-economics`. Headcount plans and pay bands: use `people-strategy-planning`.
- Monthly close, runway and cash projection: use the `/cash-close` command. Auditing existing spend for savings: use `spend-audit`.
- Whether a new shop, service or product pays back its setup cost from planned volumes and prices: use `launch-unit-economics`.

## Requirements

- Python 3.9+ standard library: `scripts/invest_calc.py` (run from this skill's folder). PyYAML is optional, only to read `inputs.yaml` in household mode; without it use `inputs.json` with the same keys.
- No paid service. Market data (rates, rents, comparables) comes from the user or a research step they approve.

## Modes

| Mode | Use | Calculator |
|---|---|---|
| 1 Single investment | ROI, payback, NPV, IRR, upside and downside, break-even, score /30 | `invest_calc.py evaluate` |
| 2 Compare options | fixed budget; quick wins first, then IRR; equivalent annual value across horizons | `invest_calc.py compare` |
| 3 Trade-off | build vs buy, lease vs buy, hire vs automate vs outsource | `invest_calc.py tco` (+ `evaluate` for benefits) |
| 4 Household | home purchase and rental combinations, refinance, big purchase | `invest_calc.py house`, `refi`, `tco` |
| 5 Plan review | six forcing questions, GREEN / YELLOW / RED verdict with cut triggers | separate subagent, `references/plan-review.md` |

`python3 scripts/invest_calc.py <mode> --example` prints an input skeleton; `--sample` runs it.

## Steps

1. **Pick the mode** from the table. A plan or budget that commits money and needs an independent opinion is mode 5.
2. **Gather inputs**, conversationally, not all at once:
   - what it is, upfront cost, useful life or contract term;
   - expected revenue gain or cost saving per month or year, ongoing costs (maintenance, subscription, salary plus benefits), when benefits start, residual value;
   - the user's confidence in each estimate (low, medium, high);
   - cost of capital or borrowing rate, hurdle rate, alternatives for the same money (including paying down debt), other options being compared.
   Work with partial data in modes 1-3 but tag each input verified, estimate or assumed. In mode 4 do not proceed with placeholder numbers: ask with `templates/house.md`; the calculator refuses `null` inputs.
3. **Run the numbers.** Write the inputs to a JSON file and run the calculator for the mode. Defaults you must state: discount rate as given (never below the borrowing rate for debt-financed spend); conservative downside = benefits 6 months later, costs +30%, benefits -20%; upside = benefits +20%; scenario weights 0.3 / 0.5 / 0.2 unless the user has better ones.
4. **Check the triggers** (`references/decision-frameworks.md`): payback beyond useful life, optimistic projections, single-customer revenue, debt financing, different horizons, sunk-cost reasoning, no alternative considered. Name each one that applies.
5. **Score** mode 1 on the six dimensions (the calculator scores ROI and payback; ask the user for strategic fit, risk, reversibility and cash flow impact).
6. **Write the answer** in this format, bottom line first:

   ```markdown
   RECOMMENDATION: Proceed | Proceed with conditions | Do not proceed

   THE NUMBERS
   | Metric | Value |
   |---|---|
   | Total investment | |
   | Annual net cash flow | |
   | Payback (simple / discounted) | |
   | ROI over <N> years | |
   | NPV at <r>% | downside / base / upside |
   | IRR | |
   | Probability-weighted NPV | |
   | Break-even benefit level | <x>% of plan |
   | Score | X/30 |

   KEY ASSUMPTIONS: every input with its tag (verified / estimate / assumed: validate before committing)
   UPSIDE CASE / DOWNSIDE CASE: what each assumes and what it yields
   RISKS TO WATCH: each with a mitigation
   NEXT STEP: one concrete action before money is committed
   ```

   Show each formula with numbers plugged in (`references/formulas.md`). For mode 2 add the allocation table; for mode 3 the total-cost table and the break-even month.
7. **Household mode extras.** Create a scenario folder `$CAPITAL_ALLOCATION_DIR/<slug>-<YYYY-MM-DD>/` (default `$HOME/Documents/capital-allocation/`, never inside the skill folder) with `inputs.yaml`, `report.md` and `comparison.md` per `templates/house.md`, then append one line to `$CAPITAL_ALLOCATION_DIR/INDEX.md`. Put lifestyle trade-offs next to the numbers and mark tax effects as estimates for an accountant to verify.
8. **Plan review (mode 5).** Spawn a general-purpose subagent with the Agent tool, pass the plan, the available numbers, this skill folder's absolute path and the "Agent instructions" from `references/plan-review.md`, and tell it to stay read-only (it may run the calculators, it must not edit files). Review its verdict before presenting it; keep its GREEN / YELLOW / RED and cut triggers intact, and add your own disagreement separately if any.

## Verification

- `python3 -m unittest discover -s tests -v` passes (from this skill's folder).
- Every number in the answer traces to a calculator run or a shown formula; NPV is reported with its rate.
- The downside case and the break-even level are in the answer; the recommendation follows the rule in the calculator output or the deviation is explained.
- Every input carries a tag; no placeholder number reached household mode.
- Mode 5: all six questions answered with a number or an explicit "missing" and its assumption.

## Pitfalls

- ROI alone hides timing: always NPV and IRR next to it.
- Optimistic benefits: decide on the conservative downside, not the base case.
- Comparing a 2-year option with a 7-year one on raw NPV: use equivalent annual value.
- Discounting debt-financed spend below the borrowing rate.
- Counting past spend ("we already invested 200k"): only incremental cost and return matter.
- Funding a negative NPV "for strategic reasons" without naming the reason and a review date.
- Household mode: treating the down payment as a cost, ignoring selling costs, forgetting vacancy or the maintenance reserve, presenting a tax estimate as fact.

## References

- `references/formulas.md`: time value, payback, scenarios, housing, refinance, tax caveats, sensitivity set.
- `references/decision-frameworks.md`: build vs buy, lease vs buy, hire vs automate vs outsource, scoring rubric, budget allocation, triggers, anti-patterns, output standard.
- `references/plan-review.md`: subagent instructions and output for mode 5.
- `templates/house.md`: household questionnaire, inputs file, comparison and report skeletons, archive index.
