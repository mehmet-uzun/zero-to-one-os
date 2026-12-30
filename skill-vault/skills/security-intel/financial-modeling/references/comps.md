# Comparable company analysis (trading comps)

A peer table of operating metrics and valuation multiples with a quartile statistics block, built so every derived number is a formula on a single set of sourced inputs.

## Contents

- [Before building](#before-building)
- [Sheet structure](#sheet-structure)
- [Choosing metrics](#choosing-metrics)
- [Operating metrics section](#operating-metrics-section)
- [Valuation multiples section](#valuation-multiples-section)
- [Statistics block](#statistics-block)
- [Notes and methodology section](#notes-and-methodology-section)
- [Sanity checks and red flags](#sanity-checks-and-red-flags)
- [Formatting defaults](#formatting-defaults)
- [Output checklist](#output-checklist)

## Before building

Ask, unless already known:

1. Preferred format or template? A user template always wins over these defaults.
2. Audience: investment committee, board, quick reference, detailed memo.
3. The question: undervaluation, efficiency, growth, cash generation, competitive positioning.
4. Context: M&A evaluation, investment decision, sector benchmarking, performance review.

Define the peer group first. Peers share business model, revenue recognition, scale band, geography and maturity. When in doubt, exclude: three true comparables beat six questionable ones. Mixing pure plays with conglomerates, or different fiscal year ends without calendarisation, is a comparability failure.

Data priority: a structured financial-data source connected to the session (for example a data MCP) if available; otherwise user-provided data and the companies' own filings and releases. A general web search result is a navigation aid, not a source. Every input carries a source comment; an input that cannot be sourced is flagged `[UNSOURCED]` and reported, never estimated silently.

## Sheet structure

```
Row 1: [SECTOR / THEME] - COMPARABLE COMPANY ANALYSIS
Row 2: Acme (ACME) - Peer B (PRB) - Peer C (PRC) ...
Row 3: As of [date] | All figures in [currency millions] except per-share amounts and ratios

OPERATING STATISTICS AND FINANCIAL METRICS   (section header)
  company rows ... | blank row | statistics rows

VALUATION MULTIPLES                           (section header)
  company rows (same order) ... | blank row | statistics rows

NOTES AND METHODOLOGY
```

Build order: headers and formats -> all raw inputs in blue with source comments -> ratio formulas row by row -> multiples -> statistics -> sanity checks -> notes. Show the user the header layout, then the input block, then margins, then multiples, before adding statistics.

## Choosing metrics

Answer the question, not every question. The "5-10 rule": about 5 operating metrics plus about 5 valuation metrics. More than 15 columns is usually noise.

| Question | Focus | Skip |
|---|---|---|
| Which company is undervalued? | EV/Revenue, EV/EBITDA, P/E, market cap | Operational detail |
| Which is most efficient? | Gross, EBITDA, FCF margins, asset turnover | Size metrics |
| Which is growing fastest? | Revenue growth, EBITDA CAGR, user or customer growth | Margins, leverage |
| Which is the best cash generator? | FCF, FCF margin, FCF conversion, capex intensity | EBITDA, P/E |

| Industry | Must have | Optional | Skip |
|---|---|---|---|
| Software / SaaS | Revenue growth, gross margin, Rule of 40 | ARR, net revenue retention, CAC payback | Asset turnover, inventory |
| Manufacturing / industrials | EBITDA margin, asset turnover, capex/revenue | ROIC, inventory turns, backlog | SaaS metrics |
| Financials | ROE, ROA, efficiency ratio, P/E, P/B | Net interest margin, loan loss reserves | Gross margin, EBITDA, EV multiples |
| Retail / e-commerce | Revenue growth, gross margin, inventory turnover | Same-store sales, CAC, GMV, take rate | Heavy R&D metrics |
| Healthcare | EBITDA margin, growth | R&D/revenue, pipeline, patent timeline | |

## Operating metrics section

Core columns: company, revenue (LTM or the stated period), revenue growth, gross profit, gross margin, EBITDA, EBITDA margin. Optional: FCF and FCF margin, net income, operating income, capex/revenue, Rule of 40 (growth % + FCF margin %), FCF conversion (FCF / operating cash flow).

```
Gross margin   =E7/C7
EBITDA margin  =G7/C7
FCF margin     =[FCF]/[Revenue]
Rule of 40     =[Growth %]+[FCF margin %]
```

Every ratio is a formula over cells on this sheet. Numerator and denominator use the same period (LTM with LTM, never LTM over a quarter).

## Valuation multiples section

Core: market cap, enterprise value, EV/Revenue, EV/EBITDA, P/E. Optional: FCF yield (FCF / market cap), PEG (P/E / growth %), P/B (asset-heavy and financials), ROE/ROA, debt/equity.

```
Enterprise value = market cap + total debt + preferred + minority interest - cash
EV/Revenue = EV / LTM revenue        EV/EBITDA = EV / LTM EBITDA        P/E = market cap / net income
```

Cross-reference rule: the multiples reference the revenue, EBITDA and net income cells already entered in the operating section. Never type the same raw number twice. Pair EV with pre-minority earnings (EBITDA, EBIT) and market cap with post-minority earnings (net income).

Companies with negative EBITDA or earnings are shown as "n.m." for that multiple, not as a negative multiple, and are valued on revenue or another positive base.

## Statistics block

After one blank row under the company rows, with no extra header row:

```
Maximum          =MAX(B7:B12)
75th percentile  =QUARTILE.INC(B7:B12,3)
Median           =MEDIAN(B7:B12)
25th percentile  =QUARTILE.INC(B7:B12,1)
Minimum          =MIN(B7:B12)
```

Apply statistics only to comparable ratios: growth, margins, multiples, yields, beta. Do not compute statistics on size metrics (revenue, EBITDA, market cap, EV): a median company size is meaningless. Use the median, not the mean, for central tendency; averages of percentages and multiples are distorted by outliers. Check that every statistics range covers exactly the company rows. The 75th percentile is where premium names trade; the 25th is discount territory.

Implied valuation for a target: apply the 25th / median / 75th percentile multiple to the target's metric to produce a range, then bridge from EV to equity value per share as in the DCF reference.

## Notes and methodology section

- Data sources and as-of dates; verification method (cross-checked to filings).
- Definitions: EBITDA (operating income + D&A, adjusted items listed), FCF (operating cash flow - capex), LTM construction, CAGR periods.
- EV construction and any adjustments (one-offs excluded, leases treatment, calendarisation for different fiscal years).
- Why these peers and these metrics; exclusions and the reason for each.

## Sanity checks and red flags

- Gross margin >= EBIT margin >= net margin normally holds, and net margin above gross margin is a formula error. EBITDA margin can exceed gross margin when D&A sits inside cost of sales, so do not treat that ordering as a test.
- Multiples in a plausible band for the sector (EV/EBITDA most often single to low double digits; P/E above 100x needs a reason); higher growth usually carries higher multiples.
- Sources disagreeing by more than 10% on the same figure: reconcile before use.
- EBITDA multiples on negative-EBITDA companies; P/E above 100x without a growth case; margins implausible for the industry.
- Different fiscal year ends, stale data without disclosure, missing data without explanation.
- Mixing market cap and enterprise value in one formula.

## Formatting defaults

User templates override. Section headers dark blue `#1F4E79` with white bold text; column headers light blue `#D9E1F2` bold; statistics rows light grey `#F2F2F2`; company rows white; blue font for inputs, black for formulas. Percentages and multiples to one decimal, amounts with thousands separators and no decimals, uniform column widths and row heights, metrics center-aligned, one blank row before statistics.

## Output checklist

- [ ] Peers truly comparable; exclusions stated
- [ ] Same periods throughout; units in row 3
- [ ] Every derived value is a formula; no duplicate raw inputs
- [ ] Every input has a source comment or an assumption explanation; `[UNSOURCED]` list reported
- [ ] Statistics (max, 75th, median, 25th, min) on every comparable ratio and on no size metric
- [ ] Sanity checks pass; red flags explained or the peer excluded
- [ ] Notes section complete; date stamp current
- [ ] Recalculated; no error values
