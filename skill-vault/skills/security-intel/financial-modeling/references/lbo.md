# Leveraged buyout (LBO) model

Sources and uses, operating projections, a multi-tranche debt schedule with cash sweep, and sponsor returns (IRR, MOIC) with sensitivity tables. Usually completed inside a template; build a standard layout only when none is provided.

## Contents

- [Template first](#template-first)
- [Colour convention](#colour-convention)
- [Sections and formulas](#sections-and-formulas)
- [Problem areas](#problem-areas)
- [Section checkpoints](#section-checkpoints)
- [Verification checklist](#verification-checklist)
- [Common errors](#common-errors)

## Template first

1. If the user attached a template, use its structure exactly: copy it and populate it, even if it has more than is needed. Never rebuild from scratch when a template exists.
2. If none is attached, ask whether they have one. If not, propose the standard layout: Assumptions, Sources and Uses, Operating Model, Debt Schedule, Returns, Sensitivities.
3. Analyse the template before filling anything: map sections and which feed which; identify the timeline (closing or pro forma column, first projection year); identify input vs formula cells from colour, borders or shading; read every row label literally; keep existing working formulas; note sign conventions.

For each empty cell: does the template already imply the calculation (comment, label, neighbouring pattern)? Did the user specify a method? Otherwise apply standard practice, document the assumption, and ask if genuinely uncertain.

## Colour convention

| Font colour | Meaning |
|---|---|
| Blue `0000FF` | Hard-coded input |
| Black `000000` | Formula with a calculation (`=B4*B5`, `=SUM()`, `=-MAX(0,B4)`) |
| Purple `800080` | Direct link to a cell on the same tab (`=B9`) |
| Green `008000` | Link to another tab (`=Assumptions!B5`) |

Fill palette as in the main skill (dark blue section headers, light blue column headers, light grey inputs, medium blue key outputs: IRR, MOIC, exit equity). Number formats: currency `#,##0;(#,##0);"-"`, percentages `0.0%`, multiples `0.0"x"`, MOIC `0.00"x"`, numbers right-aligned.

## Sections and formulas

**Sources and uses**

```
Uses:    purchase equity value + refinanced debt + transaction fees + financing fees (+ minimum cash)
Sources: each debt tranche (x entry EBITDA) + rollover equity + sponsor equity
Sponsor equity = total uses - all other sources        (the plug)
Entry EV = entry EBITDA x entry multiple
```

**Operating model**: revenue from drivers or growth, EBITDA margin path, D&A, capex, change in NWC, taxes on EBT (after interest), unlevered and levered free cash flow.

**Debt schedule** (per tranche, in priority order)

```
Beginning balance (closing balance from S&U in year 1)
- Mandatory amortisation = MIN(beginning balance, original principal x amortisation %)
- Optional prepayment (cash sweep) = MIN(beginning balance - mandatory, cash available for sweep x sweep %)
= Ending balance (never negative)
Interest = beginning balance x rate (+ undrawn fee on revolver)
Cash available for sweep = levered FCF + beginning cash - minimum cash - mandatory amortisation of all tranches
```

Sweep cash goes to tranches in seniority order: the junior tranche receives only what the senior tranche could not absorb.

**Returns**

```
Exit EV = exit-year EBITDA x exit multiple
Exit equity = exit EV - net debt at exit (- exit fees)
Cash flows to sponsor: year 0 = -sponsor equity; interim dividends positive; exit year = +exit equity
MOIC = total proceeds / total invested
IRR = IRR(cash flow range) for evenly spaced periods; XIRR(values, dates) when dates are uneven
```

## Problem areas

- **Balancing sections.** Where two totals must match (sources = uses), exactly one item is the plug, computed as the difference.
- **Tax.** References only the taxable income line and the rate; no link to the debt schedule. Decide and state whether losses create a carryforward or are ignored.
- **Circularity.** Interest on ending or average balances loops through cash flow and paydown. Use the beginning balance to break it; if the template requires average balances, use iterative calculation with a circuit-breaker toggle.
- **Cash sweep.** Respect the priority waterfall; use `MIN` and `MAX(0, ...)` so no balance goes negative and no tranche is repaid with cash that does not exist.
- **Returns signs.** Investment negative, proceeds positive; the IRR range covers every period including interim distributions.
- **Sensitivity tables.** Odd dimensions (5x5 or 7x7); axes symmetric around the model inputs (`[8.0x, 9.0x, 10.0x, 11.0x, 12.0x]` around a 10.0x base); the center cell must equal the model's actual IRR or MOIC and is highlighted; every cell a formula with mixed references (`$A5`, `B$4`); the spreadsheet's Data Table feature does not work in headless generation, so write explicit formulas. If every cell shows the same value, the references are not varying.

## Section checkpoints

Stop after each section, run its checks, show the user, and get confirmation:

1. Sources and uses: balanced table, plug correct.
2. Operating model: projected P&L, growth and margins reasonable.
3. Debt schedule: beginning and ending balances, interest, waterfall logic.
4. Returns: cash-flow series with signs, IRR and MOIC.
5. Sensitivities: every cell varies; base case lands on the center.

## Verification checklist

- [ ] Recalculated with zero error values (xlsx skill recalc script)
- [ ] Sources = uses exactly; plug correct
- [ ] Revenue and cost builds reference drivers; subtotals correct; margins reasonable
- [ ] If a balance sheet exists: assets = liabilities + equity in every period, check row shows zero
- [ ] Cash flow starts from the right income line; working-capital signs correct; ending cash = beginning + net flow
- [ ] Roll-forwards: beginning = prior ending; beginning + changes = ending
- [ ] Debt: beginning ties to sources or prior period; interest on the stated balance; paydown limited by cash and priority; no negative balances; tranche totals sum
- [ ] Returns: exit value adjustments included; signs correct; IRR/MOIC ranges complete; outputs plausible
- [ ] Sensitivities: odd grid, symmetric axes, center = model output and highlighted, all formulas, all different, directionally right (higher exit multiple -> higher IRR)
- [ ] Formatting: blue inputs, black formulas, purple same-tab links, green cross-tab links; formats applied

## Common errors

| Error | Effect | Fix |
|---|---|---|
| Hard-coded calculated values | Model does not update | Formulas referencing source cells |
| Wrong references after copying | Formulas point elsewhere | Check links and `$` anchoring |
| Circular reference | Model cannot calculate | Beginning balances for interest |
| Sections do not balance | Totals differ | One plug, computed as the difference |
| Negative balances | Paying more than exists | `MAX(0, ...)`, `MIN(...)` |
| IRR errors | Wrong signs, short range | Check signs and full range |
| Sensitivity shows one value | References not varying | Mixed references to the axes |
| Roll-forward breaks | Beginning != prior ending | Link periods explicitly |
| Mixed sign conventions | Additions become subtractions | Follow the template throughout |

For entry/exit/leverage/hold-period return sensitivities and value-creation attribution, see [returns.md](returns.md).
