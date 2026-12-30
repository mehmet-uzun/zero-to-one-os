# Modes: math and budget

## Math
1. Identify the decision. Collect units, currency, period, tax and refund treatment, margin, attribution basis, uncertainty.
2. Show the formula; map every input to an operator value or a cited artifact.
3. Validate denominators, sign, missing values, incompatible windows, unit conversions. State zero denominators; never hide them.
4. Calculate base, downside and upside where uncertainty changes the decision.
5. Keep the four revenue bases apart (metric-definitions.md).
6. Return inputs, formulas, outputs, sensitivities, decision implication.

Deterministic tool (stdlib):
```
python3 scripts/roas_calculator.py --spend 5000 --revenue 18000 --conversions 120 --clicks 2400 --margin-pct 40 [--json]
```
It reports ROAS, break-even ROAS and CPA, margin-adjusted return, contribution after ads, and a revenue downside, base, upside table. Test it: `python3 scripts/test_roas_calculator.py`.
Never invent missing financial inputs and never present a point forecast without its assumptions.

## Budget
1. Establish objective, conversion value, gross margin, cash constraints, sales capacity, attribution uncertainty, seasonality, platform minimum evidence.
2. Normalize spend and outcomes to comparable windows and definitions.
3. Compute break-even boundaries with sensitivity.
4. Split the money into: committed baseline (proven), controlled experiments, reserve capacity.
5. Compare hold, reallocate, scale, reduce, experiment using marginal evidence (return of the last increment), not blended averages alone.
6. Return a decision-complete plan: platform or campaign amount, timing, owner, guardrail, success measure, rollback trigger.

Rules:
- Scale only when end-to-end tracking is verified (a test conversion reaches the platform and the analytics source with campaign parameters). Every projection states its conversion-rate assumption. Output one decision: `scale` or `fix first`.
- Judge scaling by business-level net contribution, not by per-set ROAS alone: spend can rise while average ROAS falls and total profit still rises, until marginal return nears break-even.
- Budget steps: optional heuristic of about 20% per step with 3 to 5 days between steps; units still learning get no stacked edits.
- Spend-weighted blends only, with the formula shown.

## Decision template
`Decision: hold | reallocate | scale | reduce | experiment`
`Amount and scope`, `Why (marginal evidence)`, `Guardrail metric`, `Review date`, `Rollback trigger`.
