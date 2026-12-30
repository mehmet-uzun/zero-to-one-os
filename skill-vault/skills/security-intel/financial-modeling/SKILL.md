---
name: financial-modeling
description: "Use to build or review auditable financial models: 3-statement, startup projection and runway, DCF, comps, LBO, merger, IRR/MOIC, cap table with SAFE, note, pool, anti-dilution; investor-readiness model review. TR: finansal model kurma, model incelemesi, SAFE seyrelme, Türkiye SGK KDV."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Financial Modeling

Build spreadsheet financial models that a reviewer can audit cell by cell: every projection is a live formula, every hard-coded input carries its source, every integrity check rolls up to one master cell, and nothing is delivered before it has been recalculated with zero errors. Review mode applies the same standard to a model someone else built and grades it the way an investor reads it.

All paths below (`references/...`, `scripts/...`) are relative to the directory that contains this SKILL.md; resolve them from there, for example `D=<that directory>; python3 "$D/scripts/cap_table.py" --help`.

## When to use

- Building or completing a workbook for: an integrated three-statement model; a startup projection with burn, runway, use of funds and cap table dilution; a DCF; trading comparables; an LBO; a returns (IRR/MOIC) bridge and sensitivity grid; a merger accretion/dilution analysis.
- Filling a user's model template without breaking its formulas.
- Adding scenarios, sensitivity tables or a checks tab to an existing model you are building.
- Review mode: grading a startup's own financial model for investor readiness (assumptions, unit economics, runway, fundraising bridge) before it goes to investors, a lender or a grant panel.
- SAFE (pre or post money), convertible note conversion, option pool sizing or anti-dilution arithmetic around a round.
- A model for a company that employs, sells or is incorporated in Turkey (SGK, KDV, corporate tax, withholding, TÜBİTAK and KOSGEB cash timing).

## When not to use

- A written research report on one company (filings, earnings quality, peers, verdict): use the equity-research library method; it calls this one only when an xlsx model is wanted.
- Keeping a living thesis on a stock or theme across quarters: use the investment-thesis library method.
- Spreadsheet file mechanics with no modelling question (convert CSV, format, chart, edit cells): use the xlsx-spreadsheets skill. This method relies on it for file handling and recalculation.
- Cell-level mechanics of someone else's workbook (broken references, hard-codes inside formulas, inconsistent ranges) with no question about the business assumptions: use the spreadsheet-auditor agent recipe. Review mode here grades the substance; run both for a full review.
- A pitch deck's story and slides rather than the model behind it: use the pitch-deck-review library method.
- Multi-scenario runway what-if with cascades and hedges: use the scenario-planning library method; Review mode calls its `runway_stress.py` for the runway part.
- Subscription metrics from actuals: saas-unit-economics. Pipeline-based revenue forecast: revenue-forecast. A single spend or investment decision (NPV, payback, lease vs buy): capital-allocation. Portfolio risk and options: market-risk-options.

## Requirements

- Python 3 with `openpyxl` to write `.xlsx` headlessly: `pip install openpyxl`; verify with `python3 -c "import openpyxl"`.
- Recalculation: the xlsx-spreadsheets skill's `scripts/recalc.py`, which drives a headless open-source office suite (LibreOffice, free). Verify with `soffice --version`. If it is not installed, deliver with an explicit note that values calculate when the file is opened and were not recalculated or error-scanned here; `scripts/validate_dcf.py` will then report the missing cached values.
- Data: user-provided figures and the companies' own public filings are enough. A structured financial-data connection (for example a financial-data MCP server) is optional and preferred when configured; paid terminals are never required.
- Bundled scripts are standard-library Python except `validate_dcf.py`, which needs `openpyxl`.
- Live spreadsheet session (optional): when working inside a spreadsheet add-in (for example Office JS) instead of writing a file, set formulas through the formulas property (`range.formulas = [["=B5*B6"]]`), never values; the host recalculates, so the recalc script is skipped but the error-value scan is not. To title a merged range, write the value to the top-left cell alone, then merge and format the range.

## Model types

| Request | Reference | Bundled tool |
|---|---|---|
| Integrated IS / BS / CF, filling a 3-statement template, historicals from filings | [references/three-statement.md](references/three-statement.md) | |
| Early-stage projection, burn and runway, unit economics, use of funds, cap table and dilution | [references/startup-projection.md](references/startup-projection.md) | `scripts/cap_table.py` |
| Intrinsic value per share, WACC, terminal value, sensitivities | [references/dcf.md](references/dcf.md) | `scripts/validate_dcf.py` |
| Peer multiples with quartile statistics | [references/comps.md](references/comps.md) | |
| Sponsor buyout with debt schedule and cash sweep | [references/lbo.md](references/lbo.md) | |
| Quick IRR/MOIC bridge, value-creation attribution, 2-way return grids | [references/returns.md](references/returns.md) | |
| Acquisition EPS impact, breakeven synergies | [references/merger.md](references/merger.md) | |
| SAFE, convertible note, pool sizing, anti-dilution; Turkish company law notes | [references/cap-table-instruments.md](references/cap-table-instruments.md) | `scripts/cap_table.py --instrument` |
| Turkish employment cost, KDV, corporate tax, withholding, incentives and grants | [references/turkey-guidance.md](references/turkey-guidance.md) | |
| Review mode: grade an existing model | [references/model-review-inputs.md](references/model-review-inputs.md), [references/model-review-checklist.md](references/model-review-checklist.md) | `scripts/review_checks.py` |

Read only the reference for the model being built.

## Non-negotiables

1. **Formulas, not values.** Every projection, subtotal, roll-forward, link, ratio, discount factor and sensitivity cell is an Excel formula. With openpyxl write `ws["D15"] = "=D14*(1+Assumptions!$B$5)"`, never a number computed in Python. The only hard-coded numbers are historical actuals, assumption drivers and current market data.
2. **Colour tells what a cell is.** Blue font for hard-coded inputs, black for formulas, green for links to another sheet; purple for a plain same-sheet link when the template uses that convention (LBO). Fills stay restrained: dark blue `#1F4E79` section headers with white bold text, light blue `#D9E1F2` column headers, light grey `#F2F2F2` or white inputs, medium blue `#BDD7EE` key outputs and check rows. A user template or style guide always overrides.
3. **Every input is sourced.** Add the cell comment when the value is entered, not later: `Source: [system or document], [date], [page/table/reference], [URL]`. Assumptions get a comment explaining the reasoning. A value that cannot be sourced is marked `[UNSOURCED]` in the cell comment and listed to the user. Never invent a figure to fill a cell.
4. **Layout before formulas.** Fix every section's rows and columns, write all labels and headers, then write formulas against the locked positions. Units, currency, fiscal year end and sign convention are declared on the Assumptions tab.
5. **One place for scenario logic.** A selector cell drives a consolidation column via `CHOOSE` or `INDEX`; projections reference only that column. No nested IFs scattered through the model.
6. **A checks tab with one master cell.** Balance sheet balances, cash ties, roll-forwards tie, schedules tie to statements, no error values; the master cell reads `ALL CHECKS PASS` only when every check passes, in every scenario.
7. **Scenario hierarchy holds.** Upside > base > downside for income, EBITDA, free cash flow, margins and returns; leverage ordered the other way.
8. **Sensitivity tables you can trust.** Odd dimensions (5x5), axes symmetric around the model's inputs, center cell equal to the model's actual output and highlighted, every cell a full recalculation formula. No spreadsheet Data Table feature, no linear shortcuts, no blank or placeholder cells.
9. **Break circularity deliberately.** Interest on beginning balances by default; if average balances are required, iterative calculation plus a circuit-breaker toggle.
10. **Recalculate before delivery.** Zero `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#NULL!`, `#NUM!`, `#N/A`.

## Steps

1. **Scope.** Confirm the question, the model type, whether a template exists (use it exactly if so), units and currency, fiscal year end, projection length, scenarios wanted, data sources, and the file name. Ask only what cannot be inferred.
2. **Map or plan the layout.** For a template: list tabs, input vs formula cells, named ranges, the timeline and sign convention. For a new model: write the tab plan and row plan. Show it; get confirmation before touching cells.
3. **Inputs and historicals.** Enter them in blue with source comments; verify historical subtotals and cross-statement ties for actual years. Show the input block; confirm.
4. **Build one section at a time** in the order the reference gives (for example IS -> BS -> CF; or sources and uses -> operating model -> debt -> returns). After each section run its checks and show the result; do not build end to end and present it finished.
5. **Scenarios.** Selector, consolidation column, case blocks; flip each case and confirm the hierarchy.
6. **Sensitivities.** Build the grids by loop; confirm each center cell equals the output.
7. **Checks tab.** Wire every check to the master cell; it must pass in all scenarios.
8. **Recalculate and validate.** Run the xlsx-spreadsheets recalc script until `"status": "success"` with `"total_errors": 0`; for a DCF also run `python3 "$D/scripts/validate_dcf.py" model.xlsx`. Fix and repeat.
9. **Deliver.** The workbook plus a short note: what the model answers, key assumptions and their sources, scenario outputs, check status, the `[UNSOURCED]` list, and anything not recalculated.

## Review mode

Grade a model someone else built. The review is read-only: it never edits the founder's file.

1. **Profile.** Stage, geography, sector, traits (multi-currency, multi-entity, multi-market, annual contracts, AI-powered, grants) and source format (spreadsheet, partial, deck, conversation). Currency `TRY` or `USD`.
2. **Extract.** Fill the figures object following [references/model-review-inputs.md](references/model-review-inputs.md): units and scale first, payroll across all departments, recognised revenue not collections, actuals over forecast, KDV out of revenue. Record a source for every figure.
3. **Gates.** Run `python3 "$D/scripts/review_checks.py" --input review.json`. Three or more critical figures missing: ask the founder or take the qualitative path; never estimate a missing figure. Clear or explain every implausibility flag before computing anything.
4. **Compute.** Runway projected and static, burn multiple, CAC payback, dilution of the raise (`cap_table.py`), runway stress with the scenario-planning method's `runway_stress.py`.
5. **Grade.** All 46 items of [references/model-review-checklist.md](references/model-review-checklist.md) with a one-line evidence note each; record statuses in `review.json` and rerun the script for the score and band. Grade every item; the script sets gated items to not applicable.
6. **Report.** Verdict band and score (provisional if items are unassessed), fatal items, the three highest-impact fixes with cell or slide references, runway table, per-category table, and what was not checked. For Turkish companies apply [references/turkey-guidance.md](references/turkey-guidance.md) and mark every rate with its `as_of` and "confirm".

## Choosing a valuation method

| Company type | Primary | Cross-check |
|---|---|---|
| Mature, stable, high payout | Dividend discount or DCF | P/E against own history and peers |
| Mature, low payout | DCF | Trading comps |
| High growth | DCF with a long explicit period | EV/Sales or EV/gross profit comps, PEG |
| Cyclical | Mid-cycle EV/EBITDA, P/B | DCF on normalised margins; never a trailing P/E at the peak |
| Diversified group | Sum of the parts less holding costs and discount | Look-through earnings |
| Loss-making | EV/Sales or EV/gross profit | DCF to a stated steady state |
| Banks and insurers | P/B against ROE, dividend discount | Not EV multiples |

Use at least two methods. If they differ by more than 30%, revisit the assumptions behind each before reporting a blended value, and say which assumption explains the gap.

## Verification

- Recalc output shows `"status": "success"` and `"total_errors": 0` (or the delivery note states that recalculation was not possible here).
- The master check reads `ALL CHECKS PASS` with the selector set to each scenario in turn.
- Each sensitivity table's center cell equals the model output it is built around; neighbouring cells differ and move in the expected direction.
- DCF: `validate_dcf.py` returns PASS; any warning (TV share, WACC band) is explained in the delivery note.
- Dilution: `cap_table.py` ends with `ALL CHECKS: PASS`; `cap_table.py --self-test` passes. Instruments: `--instrument` exits 0 and the delivery note carries its reliance line and assumed terms.
- Review mode: `review_checks.py` output shows the gate result, every flag cleared or explained, the score marked final or provisional; each failed item has an evidence note.
- Script tests: `python3 "$D/scripts/test_cap_table.py"` and `python3 "$D/scripts/test_review_checks.py"` end with `OK`.
- Spot check: change one driver and confirm the change reaches the output; change the selector and confirm the consolidation column switches.
- The `[UNSOURCED]` list is empty or disclosed.

## Pitfalls

- Computing in Python and pasting numbers: the model looks right and is dead.
- Writing formulas before the layout is fixed, then inserting rows: references shift silently.
- Operating expenses driven off gross profit instead of revenue.
- Share-based compensation added to retained earnings: it credits paid-in capital.
- Terminal growth at or above WACC, or above long-run nominal growth of the currency; terminal value carrying more than three quarters of EV without comment.
- Net cash entered as debt in the bridge; basic instead of diluted shares.
- Mixing periods (LTM over quarterly), or EV with post-minority earnings.
- Even-sized sensitivity grids with no center, or a center that does not equal the output.
- Statistics computed on size metrics in comps; averaging multiples instead of taking the median.
- A sweep that repays debt with cash that does not exist; balances going negative.
- Burn defined with the wrong sign, so runway reads negative when cash is fine.
- One country's tax rule (loss utilisation cap, rate) hard-coded as if universal.
- Delivering a model nobody recalculated: openpyxl writes formulas without results.
- Review mode: reading a model in thousands at face value; taking collections as revenue; filling a missing figure with a typical value to get past the sufficiency gate.
- A SAFE or note converted on the wrong denominator: the document defines it, the default is only a starting point.
- Turkish rates quoted without a date: every SGK, KDV, tax and grant figure needs its `as_of` and a confirmation note.

## References

- [references/three-statement.md](references/three-statement.md): linkages, structures, schedules, loss carryforward, checks tab, template completion, extracting historicals, formatting.
- [references/startup-projection.md](references/startup-projection.md): cohort revenue, hiring plan, burn and runway, unit economics, P10/P50/P90 scenarios, use of funds, dilution, ten-section report.
- [references/dcf.md](references/dcf.md): architecture, WACC, terminal value, bridge, scenario blocks, sensitivity formulas, validation, troubleshooting.
- [references/comps.md](references/comps.md): peer selection, metric choice by question, statistics block, sanity checks.
- [references/lbo.md](references/lbo.md): template-first workflow, sources and uses, debt waterfall, returns, checkpoints.
- [references/returns.md](references/returns.md): IRR/MOIC bridge, attribution with reconciliation, four return grids.
- [references/merger.md](references/merger.md): purchase price, pro forma EPS, breakeven synergies, sensitivities.
- [references/model-review-inputs.md](references/model-review-inputs.md): figures to extract, extraction pitfalls, data sufficiency gate, implausibility guards.
- [references/model-review-checklist.md](references/model-review-checklist.md): 46 review items with gates, scoring and bands, report shape.
- [references/cap-table-instruments.md](references/cap-table-instruments.md): SAFE pre and post money, convertible note, pool sizing, anti-dilution, Turkish company law notes.
- [references/turkey-guidance.md](references/turkey-guidance.md): SGK employer cost, KDV, corporate tax, withholding, R&D incentives, TÜBİTAK and KOSGEB, each with `as_of`.
- `scripts/cap_table.py`: round-by-round cap table with exact option-pool shuffle, exit split, self-checks; `--instrument` for SAFEs, notes, pool sizing and anti-dilution.
- `scripts/review_checks.py`: data sufficiency gate, implausibility flags, gated checklist score.
- `scripts/validate_dcf.py`: DCF workbook checks (structure, recalculation state, error values, g < WACC, WACC band, TV share).
