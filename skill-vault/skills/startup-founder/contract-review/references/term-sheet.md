# Term sheet module (optional)

Use only when the document is a priced-round term sheet. Viewpoint: the company and its founders. Not legal advice; venture or securities counsel reviews before signing.

## The three clauses that drive most of the economics

1. **Liquidation preference.** Multiple (1x standard; 2x only in distressed rounds), participating or not (non-participating: investor takes preference or converts; participating: takes both), cap on participation (2-3x). Hostile: participating uncapped, multiples above 1x, stacked preferences.
2. **Option pool, pre- or post-money.** A pool created pre-money comes out of existing holders (the "option pool shuffle"): a 10% pre-money pool on a 30M pre-money turns into roughly 26-27M effective pre-money. Size the pool to an 18-month hiring plan, or put the top-up post-money.
3. **Anti-dilution.** None (rare), broad-based weighted average (standard), narrow-based (more dilutive), full ratchet (hostile).

## Company-friendly defaults

| Clause | Default to aim for |
|---|---|
| Liquidation preference | 1x non-participating |
| Anti-dilution | Broad-based weighted average |
| Option pool | 8-12%, post-money or sized to a hiring plan |
| Board (early round) | 2 founders / 1 investor / 1 independent |
| Founder vesting | 4 years, 1-year cliff, credit for time served |
| Acceleration | Double-trigger (change of control plus termination without cause) |
| Pro-rata | Lead and major investors only, by ownership threshold |
| Drag-along | Founder consent or a price floor (for example above 3x the preference) |
| Protective provisions | Fundamental changes only: new senior or pari passu stock, charter changes, sale or liquidation, board size, dividends, major debt |
| Information rights | Quarterly and annual financials plus annual budget |
| Dividends | None, or non-cumulative when declared |
| ROFR and co-sale | Standard, with a carve-out for modest founder secondary |
| MFN (notes and SAFEs) | Avoid; if needed, narrow its scope |
| No-shop | 30-45 days, ending at signature of definitive documents |

Push back on protective provisions that cover budgets, hiring, compensation or individual contracts, and on monthly reporting, observer seats or inspection at will at early stages.

## Negotiation

- A term sheet has 25-40 clauses. Fight for three: preference flavour, pool size and timing, board control and protective provisions.
- Anchor on the market-standard model documents; deviations signal posture and are easy to reject by reference to the standard.
- Walk-away set: participating uncapped preference, full ratchet, investor-controlled board at an early round, cumulative dividends. One may be justified by a distressed cap table; all of them never.

## After signing

The no-shop runs: decline other investors only. Definitive documents (purchase agreement, investor rights, voting, ROFR and co-sale) take 4-6 weeks. Closing conditions: legal opinion, officer certificate, charter filing, capitalisation confirmation; funds usually arrive 1-3 days after the charter filing.

## Analyzer

```bash
python3 "$SKILL_DIR/scripts/term_sheet_analyzer.py" term_sheet.json            # readable
python3 "$SKILL_DIR/scripts/term_sheet_analyzer.py" term_sheet.json --format json
```

Input schema is in the script docstring (`--help`). Missing keys fall back to market defaults and are listed as "assumed": confirm each one against the document. Grades: COMPANY_FRIENDLY 85+, NEGOTIATE 65-84, HOSTILE below 65. Cross-check dilution with a cap table model before deciding.
