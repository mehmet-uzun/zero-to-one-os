# Valuation traps: the ten checks before calling anything cheap

Use this when: a screen or a first valuation says the stock is cheap (or that an expensive multiple is justified). Run every row at Stage 3 (screen) and again at Stage 6 (valuation). Each trap is a reason the headline multiple misstates the economics; a trap found is a finding in the report, not a footnote.

| # | Trap | How to detect | What to do instead |
|---|---|---|---|
| 1 | Low P/E at a cyclical peak | Margins and returns at the top of their own 10-year range; P/E lowest when earnings are highest; capacity being added across the industry | Value on mid-cycle earnings; read `references/13-situations.md` (cyclicals) |
| 2 | Growth multiple justified by an unsustainable growth rate (PEG misuse) | Growth rate far above the company's own history or the market's size; growth funded by leverage or acquisitions | Reverse DCF: state the growth the price implies and test it against history and runway |
| 3 | Low P/B with value destruction | ROE persistently below the cost of equity; book value made of assets that cannot earn their carrying value | Justified P/B = (ROE - g) / (cost of equity - g); a discount can be fair |
| 4 | Goodwill time bomb | Goodwill and acquired intangibles above about 30% of equity; acquisitions underperforming their deal cases | Return on tangible capital; impairment test assumptions; strip acquisition-driven growth |
| 5 | Receivables trap | Receivables or unbilled revenue growing faster than revenue; rising days sales outstanding; concentrated or government counterparties | Cash conversion over 3-5 years; ageing schedule; `references/07-forensic-red-flags.md` |
| 6 | Capitalisation trap | Development costs, interest or customer-acquisition costs capitalised more than peers; capex far above depreciation without growth | Restate as if expensed and recompute margins and multiples |
| 7 | One-off gains in the earnings base | Large gap between reported and recurring profit: asset sales, subsidies, fair-value gains, reserve releases | Value on recurring operating profit; list each exclusion |
| 8 | Dilution ignored | Options, RSUs, convertibles, warrants, pending share issuance | Fully diluted share count (treasury-stock method); dilution map in `references/16-market-mechanics-and-tax.md` |
| 9 | Related-party leakage | Purchases from or sales to controlled entities off market terms; loans and guarantees to related parties | Adjust earnings for off-market terms; governance gate in `references/11-scoring-rubric.md` |
| 10 | Currency exposure | High share of revenue or costs in foreign currency; unhedged foreign borrowing | Restate earnings at a stressed exchange rate; separate translation from transaction effects |

Report as a checked list:

```
Valuation-trap check
- [x] Cyclical peak? No: margins at the 40th percentile of their 10-year range [FY25 AR, computed]
- [x] Goodwill / equity: 12% [FY25 AR, Note 8], below the 30% flag
- [ ] Recurring vs reported profit: 15% gap from a one-off subsidy [FY25 AR, Note 21], valued on recurring
```

Cross-check rule: use at least two valuation methods suited to the sector playbook. If they differ by more than 30%, revisit the assumptions behind each and explain the gap before reporting any blended figure.
