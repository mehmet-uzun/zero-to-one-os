# Merger model (accretion / dilution)

Pro forma earnings per share of an acquirer after buying a target, with purchase price analysis, sources and uses, synergy and consideration-mix sensitivities, and breakeven synergies.

## Inputs

| Party | Inputs |
|---|---|
| Acquirer | Share price, diluted shares, LTM and NTM EPS (reported and adjusted), P/E, pre-tax cost of debt, marginal tax rate, cash, existing debt, interest earned on cash |
| Target | Share price and diluted shares if listed, LTM and NTM net income or EPS, net debt, enterprise or equity value |
| Deal | Offer price per share or premium, consideration mix (% cash, % stock), new debt raised, synergies (revenue and cost) with phase-in, transaction and financing fees, expected close date |

## Purchase price

| Item | Formula |
|---|---|
| Offer price per share | current price x (1 + premium) |
| Equity purchase price | offer price x target diluted shares |
| Enterprise value | equity price + target net debt assumed or refinanced |
| Implied EV/EBITDA, P/E | EV / target EBITDA; offer price / target EPS |

## Sources and uses

| Sources | Uses |
|---|---|
| New debt | Equity purchase price |
| Acquirer cash on hand | Refinanced target debt |
| New acquirer shares issued (stock portion / acquirer price) | Transaction fees |
| | Financing fees (amortised over the debt term) |

Totals must match; one item is the plug.

## Pro forma EPS, years 1-3

```
Acquirer standalone net income
+ Target net income
+ Synergies x (1 - tax rate) x phase-in %        (year 1 is often only 25-50% of run-rate)
- Foregone interest on cash used x (1 - tax rate)
- Interest on new debt x (1 - tax rate)
- Amortisation of new intangibles from purchase price allocation x (1 - tax rate)
- Amortisation of financing fees x (1 - tax rate)
= Pro forma net income
Pro forma shares = acquirer diluted shares + new shares issued
Pro forma EPS = pro forma net income / pro forma shares
Accretion / (dilution) % = pro forma EPS / acquirer standalone EPS - 1
```

Show reported and adjusted (cash) EPS when amortisation of acquired intangibles is material. Use the acquirer's marginal tax rate for synergies and interest adjustments. For stock consideration, the exchange ratio uses the acquirer's current price; state the dilution from new shares.

Purchase price allocation: excess of purchase price over the target's book equity is allocated to identifiable intangibles (amortised, hitting reported EPS) and goodwill (not amortised under most current standards, tested for impairment). Record the split and the useful lives as sourced or stated assumptions.

## Sensitivities (5x5, center = base case)

1. Accretion/dilution vs synergies (rows) and offer premium (columns), axes symmetric around the base values (for example premiums 15/20/25/30/35% around 25%).
2. Accretion/dilution by year vs consideration mix (100% cash, 75/25, 50/50, 25/75, 100% stock).

The center cell equals the base-case accretion and is highlighted; every cell recomputes pro forma EPS.

## Breakeven synergies

Pre-tax synergies required for year-1 pro forma EPS to equal standalone EPS:

```
Breakeven synergies = (standalone EPS x pro forma shares - pro forma net income excluding synergies)
                      / ((1 - tax rate) x year-1 phase-in %)
```

Report it next to management's synergy estimate and the phase-in assumption.

## Output

Assumptions tab; sources and uses; pro forma income statement; accretion/dilution summary; sensitivity tables; breakeven analysis; a one-page merger-consequences summary.

## Checks

- Sources = uses; shares issued x acquirer price = stock consideration.
- Pro forma net income reconciles line by line to the components above.
- All-cash case shows zero new shares; all-stock case shows zero new debt (unless refinancing).
- Accretion moves the expected way in the sensitivities (more synergies -> more accretive; higher premium -> less).
