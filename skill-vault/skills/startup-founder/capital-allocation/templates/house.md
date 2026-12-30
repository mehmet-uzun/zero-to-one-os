# Household purchase template

For mode 4 (household scenarios). Ask the questions in one structured, numbered batch. Do not proceed with placeholder numbers: wrong inputs make a dangerous model. Unknowns stay `null` until the user gives a number or explicitly accepts a stated assumption.

## Questionnaire

**Property**
1. Nickname for filing (and address, optional).
2. Purchase price.
3. Closing costs (% of price; typical range 2-5%; if unknown, use 3% and flag it).
4. Down payment (% or amount; confirm which).

**Financing**
5. Interest rate, fixed or variable (note which).
6. Term in years.
7. Mortgage insurance, if the down payment triggers it (monthly amount).
8. Loan type, if it affects insurance or qualification.

**Holding costs**
9. Property tax (annual; take it from the listing or the assessor, not a rule of thumb).
10. Home insurance (annual).
11. Owners' association fees (monthly).
12. Owner-paid utilities (monthly; the owner's share if rooms are rented).
13. Other recurring (garden, pest control, pool).

**Renovations (one-time)**
14. Line items (kitchen, bathrooms, flooring, paint, annex or unit buildout, roof or heating if needed, landscaping) plus a 15-25% buffer for permits and overruns.
15. Timeline in months (decides when rental income can start).

**Maintenance**
16. Year-1 expected repairs (from the inspection).
17. Annual maintenance budget (default 1% of price per year; 2% for older property).

**Rental units** (each)
18. Monthly rent (verify against local comparables).
19. Ready from month (after renovation).
20. Utilities: owner pays, tenant pays, split.
21. Vacancy (typical: 5-10% for a self-contained unit, 10-15% for a room; higher for short stays).
22. Short or long term (short stays: higher gross, higher costs and management).
23. Self-managed or property manager (typical 8-12% of rent collected; short stays 20-30%).

**Tax**
24. Whether any tax effect should be modeled; if yes, the rule and rate from the user or their accountant. Otherwise excluded and flagged.

**Personal context**
25. Current monthly housing cost (the baseline).
26. Household income (affordability check).
27. Cash available for down payment, closing and reserves (keep about 6 months of costs in reserve after closing).
28. Time horizon (default 10 years; also show 5 and 30 if asked).

**Lifestyle (not in the math, always in the report)**
29. Comfort with sharing the home, by partner or household member.
30. Commute and location changes.
31. Family plans that affect the neighborhood choice.
32. Exit plan (how long to live there; sell or rent out later).

## Inputs file

Save as `inputs.yaml` in the scenario folder (`inputs.json` with the same keys if PyYAML is not installed). It is the source of truth; `report.md` and `comparison.md` are generated from it. Print a JSON starting point with `python3 scripts/invest_calc.py house --example`.

```yaml
currency: USD
property: {nickname: "Elm Street", purchase_price: 850000, down_payment_pct: 20, closing_costs_pct: 3}
financing: {rate_pct: 6.5, term_years: 30, pmi_monthly: 0}
holding: {property_tax_annual: 12000, insurance_annual: 1800, hoa_monthly: 0, utilities_owner_monthly: 250}
renovations:
  items:
    - {item: "Kitchen refresh", cost: 25000}
    - {item: "Annex buildout", cost: 65000}
    - {item: "Buffer 20%", cost: 18000}
  timeline_months: 4
maintenance: {year_1_repairs: 8000, annual_pct_of_price: 1.0}
rental:
  property_management_pct: 0
  units:
    annex: {monthly_rent: 2200, vacancy_pct: 8, ready_month: 5}
    bedroom_1: {monthly_rent: 1100, vacancy_pct: 12}
scenarios:            # optional; default = baseline, each unit alone, all units
  - {name: "Baseline", rent_units: []}
  - {name: "A: annex", rent_units: [annex]}
  - {name: "B: annex + room", rent_units: [annex, bedroom_1]}
assumptions: {appreciation_pct: 3.0, alternative_return_pct: 4.0, selling_cost_pct: 6.0, rent_growth_pct: 2.0}
tax: {adjustment_monthly: 0}   # only with a rule supplied by the user
personal: {current_housing_monthly: 3500, household_income: 250000, cash_for_close: 220000, time_horizon_years: 10}
lifestyle: {sharing: "open to the annex; not to room rentals in year 1", commute_minutes: 25, exit_plan: "5-10 years, then rent out"}
```

Conservative defaults: vacancy 8% rather than 5%, appreciation 3% rather than 6%, a 20% renovation buffer.

## `comparison.md`

```markdown
# <nickname>: scenario comparison

Date: YYYY-MM-DD · Horizon: 10 years · Key assumptions: 3%/yr appreciation, 4% alternative return, 8% vacancy

| Scenario | Net monthly cost | 10-yr cash out | Equity @ 10y | Own vs keep renting | Notes |
|---|---:|---:|---:|---:|---|
| Baseline | | | | | no rental income |
| A: annex | | | | | rent X/month from month 5 |

## Headline
<1-2 sentences: which scenario wins on cash flow, which on lifestyle, where the tipping points are>

## Sensitivity
- Rate +1 point: <impact>
- Rents -20%: <impact>
- Renovation +30%: <impact>
- Vacancy x2: <impact>
- Appreciation 0%: <impact>

## Open questions
- <what would change the recommendation>
- <what to research next (local rents, rates, inspection)>
```

## `report.md`

Inputs with their source and confidence; the full calculation output; an "inputs incomplete" block at the top if any estimate is unverified:

```markdown
> Inputs incomplete. These are estimates; verify before acting:
> - closing_costs_pct: 3% (typical, not verified for this property)
> - annex monthly_rent: 2,200 (estimate; verify with local comparables)
```

then lifestyle trade-offs, tax caveats ("estimate only, verify with an accountant") and the decision that remains with the household.

## Archive

Scenario folder: `$CAPITAL_ALLOCATION_DIR/<slug>-<YYYY-MM-DD>/` (default `$HOME/Documents/capital-allocation/`). Never inside the skill folder: installs and upgrades replace it. Append one line to `$CAPITAL_ALLOCATION_DIR/INDEX.md` (create it if missing):

```markdown
- 2026-06-26 [Elm Street](elm-street-2026-06-26/) house: <headline>
```
