---
name: equity-research
description: "Use for an evidence-based fundamental report on one listed or pre-IPO company: primary filings, peer comparison, earnings quality, forensic accounting, IPO mode, private company DD questions. TR: hisse analizi, şirket temel analizi, bilanço okuma, halka arz incelemesi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Equity Research

Produce an evidence-backed fundamental analysis of one company, benchmarked against the right peers and its own history, delivered as a written report plus a sector-relative scorecard, with every figure traced to a primary document.

All paths below (`references/...`, `scripts/...`, `examples/...`) are relative to the directory that contains this SKILL.md; resolve them from there, for example `D=<that directory>; python3 "$D/scripts/verify_data.py" --help`.

**The governing principle: a financial metric means nothing until you know the sector it came from and the company's own history.** A 20% operating margin can be exceptional in distribution and mediocre in software; the higher-margin business may need three times the capital. So never rank on a single metric, and always compare like with like: sector peers and the company's own 5-10 year record. For banks, insurers, REITs and miners the generic ratios are undefined or inverted; they need their own metric sets.

## When to use

- "Analyse this stock", "is this company any good", "is it cheap or expensive", compare a company with its sector or peers.
- Accounting-quality questions: "is the profit real", "why is profit rising but cash isn't", auditor qualification, related-party concerns (Forensic mode).
- A company that is not yet trading: an open or upcoming IPO, a draft offer document (IPO mode).
- A private company under diligence: preparing questions for management, expert or customer calls (private-company DD mode).
- A post-results update on a company already analysed (earnings-update mode).

## When not to use

- Personalised investment advice, position sizing, portfolio allocation or trading signals: out of scope. The output is research, not a recommendation for anyone's money.
- Building a spreadsheet model (three-statement, DCF workbook, comps workbook, LBO): use the financial-modeling library method; this method calls it when a workbook is wanted.
- Keeping a thesis alive across quarters, theme or value-chain scans, investor-lens tests: use the investment-thesis library method.
- Portfolio or position risk (VaR, drawdown, options): market-risk-options. An internal capex or project decision: capital-allocation. Operating SaaS metrics from a company's own actuals: saas-unit-economics.

## Requirements

- Web search and page fetch (or user-supplied documents). No paid data is needed: annual reports, interim filings, exchange announcements, transcripts and rating rationales are free in most markets.
- Python 3.8+ for the bundled scripts; all are standard library only. Verify with `python3 "$D/scripts/verify_data.py" --example`.
- Optional: US filings by script through `scripts/edgar_fetch.py` (public SEC endpoints, no key; requires a contact e-mail in the User-Agent). A connected financial-data source can speed up locating documents, but figures are still cited to the documents.

## Non-negotiables

1. **Never invent a number.** Every figure carries a source and a period ("FY25 annual report, consolidated, p.112"; "10-K FY2025, Item 8"). If a number cannot be sourced, write `not available` and say what would be needed. Recalled financials are stale and often wrong; do not use them.
2. **Documents are the source of record.** Tier 1 primary filings, Tier 2 company-published secondary (transcripts, presentations), Tier 3 regulator and rating-agency records. Aggregator sites and news are Tier 4: navigation and labelled cross-checks only, never the cited source. The one exception is current price and market cap, which carry an as-of date.
3. **Read the whole filing, not just three statements.** Business and risk factors, MD&A across years, the auditor's report and key audit matters, related parties, contingent liabilities, segment data, governance and ownership: this is where the moat, the governance and the landmines are. Runbook: `references/15-document-diligence.md`.
4. **State basis, currency and units.** Consolidated or standalone; currency; scale (thousands, millions, or local units such as crore). A 10x unit error is common.
5. **Recency first.** State the latest reported period and the date events were checked to. A trigger that already fired is a present finding, not a future risk.
6. **Analysis, not advice.** Bull case, bear case, valuation range and falsifiers are research. "Buy 50 shares" is not. Every report ends with the research disclaimer.
7. **Show uncertainty honestly.** Estimates are labelled with their assumption and sensitivity. A range beats a two-decimal target off a hand-waved growth rate.

## Depth modes

Announce the mode at the start.

| Mode | When | Covers |
|---|---|---|
| Screen | "quick take", "worth a look?" | Stages 0-3 plus a valuation sanity check; short, explicitly provisional verdict |
| Standard (default) | "analyse this stock" | All stages at moderate depth; full report and scorecard |
| Deep dive | "thorough", "maximum depth", a position someone intends to size | All stages at full depth; situation playbook, document diligence, forensic pass, scenario valuation, mandatory challenge pass |
| Forensic | "is the profit real", "are the accounts reliable", cash does not match profit | Can these accounts bear weight? Follow `references/18-forensic-mode.md` (stages F0-F5; verdict A no concerns, B aggressive but disclosed, C unexplained anomalies, D structural integrity risk, U insufficient evidence). No valuation. |
| IPO | Not yet trading: open or upcoming IPO, draft or final offer document | No market price or public record. Follow `references/19-ipo-mode.md` (stages I0-I7). A company listed within the last two years uses Standard with the recent-IPO overlay in `references/13-situations.md`. |
| Private-company DD | A diligence meeting or call on a private company | Follow `references/private-company-dd.md`: question banks by meeting type, benchmarks, red flags, one-page prep |
| Earnings update | New results for a company already covered | Freshness gate and beat/miss structure in `references/staged-report.md` |

A long initiation-style report (tens of pages, charts, model) runs the Standard workflow through the staged pipeline in `references/staged-report.md`, with a prerequisite check before every stage and no placeholders.

## Steps

Forensic, IPO and private-company DD modes follow their own runbooks. Otherwise work the stages in order: classifying the sector before computing ratios is what stops the wrong metric set being applied.

1. **Stage 0: identity.** Company, listing market(s), ticker, ISIN; which security (ordinary, dual-class, ADR/GDR, a holding company above the operating company); reporting currency, unit convention and fiscal year end; consolidated vs standalone basis (consolidated is almost always right); market cap, EV, free float. Read the market appendix for the listing market (`references/markets/README.md`).
2. **Stage 1: acquire documents, then data.** Follow `references/01-data-sourcing.md`. Obtain the latest annual report (ideally five years), the last 4-8 interim results, the last two earnings-call transcripts, the latest investor presentation, 4-8 quarters of shareholding or ownership filings, the latest rating rationale, and the offer document if listed in the last 3-4 years. For US filers use `references/filings-access.md`. If a document cannot be obtained, ask the user for it by name. Extract five years of statements, eight quarters of trend and the ownership history, each figure cited to document and page. Extract the non-financial record too (business and strategy, risk factors diffed across years, auditor's report, related parties, contingent liabilities, governance, segment KPIs); a section that is empty this year is recorded as "read, nothing material". Even in Screen mode, read the auditor's report, any statutory auditor annexure's fraud, unpaid-dues and default clauses, and the ownership and pledge pattern before forming a view. Figures the user supplies from an aggregator are labelled `aggregator-sourced, unverified` until traced to a filing.
3. **Recency gate.** Search for anything published after your newest data point: results, rating actions, regulatory or court decisions, approvals, block deals, management changes, guidance. Record one line: "Most recent period incorporated: Q1 FY27, published 11-Jul-2026; events checked to 22-Jul-2026." Use `references/filing-signals.md` for the dated event list.
4. **Verify the intake.** Put the gathered figures in an intake file and run `python3 "$D/scripts/verify_data.py" intake.json` (`--template` prints an annotated blank). Fix every error-level finding: missing source or period, cross-source divergence above 10%, mixed consolidated and standalone, unit slips, a newer reported period not incorporated, headline figures sourced only from an aggregator. Details: `references/21-data-integrity-tools.md`.
5. **Stage 2: classify sector and situation.** Pick the sector playbook from the router below and read it before computing anything. Check situation overlays in `references/13-situations.md` (loss-making growth, deep cyclical, turnaround, spin-off, holding company, recent IPO, state-owned, serial acquirer, controlling-shareholder companies). A deep cyclical at a trailing P/E of 5 is usually expensive, not cheap.
6. **Stage 3: kill criteria and red flags.** Read `references/07-forensic-red-flags.md`, `references/08-governance.md` and `references/valuation-traps.md`. Screen: cash flow persistently below profit, receivables outgrowing sales, auditor qualification or resignation, rising controlling-shareholder pledges, related-party leakage, recurring "one-offs", restatements, opaque structure, unsustainable leverage. Report anything serious early and prominently. Escalate to Forensic mode when valuation becomes pointless until an integrity question is resolved; tell the user why.
7. **Stage 4: core analysis.** `references/02-core-factors.md` (business, moat, industry, growth, reinvestment runway) with `03-earnings-quality.md`, `04-balance-sheet-and-cashflow.md`, `05-returns-and-dupont.md`, and the document record from Stage 1 analysed alongside the ratios: MD&A promise versus delivery, related parties, contingent liabilities, segment ROCE, governance and auditor signals. When management quality is uncertain or is the thesis, add `references/management-credibility.md`. Compute ratios with `python3 "$D/scripts/ratios.py" inputs.json` (`--sector banks|nbfc|insurance|reit` triggers the sector gate).
8. **Stage 5: peers and own history.** Build the peer set explicitly (`references/10-peer-set.md`): same sub-sector, business model, capital intensity, accounting regime, aligned fiscal periods. Benchmark every key metric against peers and against the company's own 5-10 year record.
9. **Stage 6: value it.** Use the method the sector playbook specifies (P/B against ROE for banks, embedded value for life insurers, AFFO and cap rates for REITs, mid-cycle EV/EBITDA for miners, EV/EBITDAR for airlines), following `references/06-valuation.md`. Always include the reverse-DCF question: what growth does today's price imply? Run `python3 "$D/scripts/valuation.py" inputs.json` for the EV bridge, multiples, reverse DCF, forward DCF and probability-weighted scenarios; it fails on terminal growth at or above WACC. Use two methods; if they differ by more than 30%, explain the gap.
10. **Stage 7: risk, bear case, invalidation.** `references/09-risk-and-macro.md`. Write the strongest honest bear case, not a strawman, and list specific, observable, time-bound events that would invalidate the thesis. Apply `references/16-market-mechanics-and-tax.md` for tradeability, dilution and supply calendar; flag holder-level frictions without giving tax advice.
11. **Stage 8: score and write.** Score with `references/11-scoring-rubric.md` and `python3 "$D/scripts/score.py" input.json` (multi-business groups: a `segments` array; `--example-segments` prints one). Write with `references/12-report-template.md`, calibrated against `examples/standard-analysis-example.md` and `examples/forensic-analysis-example.md` (fictional by design; never a source of figures).
12. **Stage 9: challenge the draft.** Follow `references/20-challenge-pass.md`: identify what the verdict rests on, attack those claims (skeptic, auditor, short-seller, methodologist lenses), re-trace the numbers, test a different peer set and weight preset. Prefer a separate context: spawn a subagent with the draft, the intake file and the challenge-pass reference, and act on its findings. Mandatory in Deep dive, recommended in Standard, skipped in Screen. The verdict must be able to move.
13. **Stage 10: lint and deliver.** Run `python3 "$D/scripts/lint_report.py" report.md` and fix every error (`--strict` treats warnings as errors; `--aggregators site1,site2` names extra aggregator sites you used). Save as `<TICKER>-analysis-<YYYY-MM-DD>.md` unless the user asks otherwise, and summarise the key findings in chat.

## Sector router

Read the matching playbook at Stage 2. For a group spanning sectors, use the segment that drives most of the profit, note the others, and send conglomerates to the holding-company playbook with a sum-of-the-parts valuation. Sub-sector guidance: `references/sectors/_index.md`.

| If the company is... | Read |
|---|---|
| A deposit-taking bank or lender | `references/sectors/banks.md` |
| A non-bank lender, housing finance company | `references/sectors/nbfc.md` |
| A mortgage REIT, BDC, private-credit vehicle, lessor | `references/sectors/mortgage-reit-specialty-finance.md` |
| A life, general, health or P&C insurer | `references/sectors/insurance.md` |
| An insurance broker, MGA, TPA or distribution platform | `references/sectors/insurance-brokers-services.md` |
| IT services, software, SaaS, internet platform | `references/sectors/it-saas.md` |
| Staffing, consulting, advertising, professional services | `references/sectors/people-businesses.md` |
| Pharma, CDMO, hospitals, diagnostics, devices | `references/sectors/pharma-healthcare.md` |
| A pre-revenue clinical-stage drug developer | `references/sectors/biotech-clinical.md` |
| FMCG, consumer staples, branded consumer, QSR | `references/sectors/fmcg-consumer.md` |
| Automobiles, components, tyres | `references/sectors/auto.md` |
| Steel, aluminium, mining, commodity producers | `references/sectors/metals-mining.md` |
| Oil and gas: upstream, refining, marketing, gas utilities | `references/sectors/oil-gas.md` |
| Power generation, transmission, regulated utilities | `references/sectors/utilities-power.md` |
| Waste, landfill, recycling, water treatment | `references/sectors/waste-environmental.md` |
| Real estate developers, REITs, infrastructure trusts | `references/sectors/realestate-reit.md` |
| Infrastructure, EPC, capital goods, defence | `references/sectors/infra-capitalgoods.md` |
| Telecom, towers, broadcasting, media, streaming | `references/sectors/telecom-media.md` |
| Airlines, hotels, travel, restaurants, OTAs | `references/sectors/aviation-hotels.md` |
| Retail chains, e-commerce, marketplaces, quick commerce | `references/sectors/retail-ecommerce.md` |
| Specialty chemicals, agrochemicals, fertilisers, cement | `references/sectors/chemicals-cement.md` |
| Holding companies, conglomerates, asset managers | `references/sectors/holdco-assetmgr.md` |
| Shipping, tankers, ports, trucking, logistics | `references/sectors/shipping-logistics.md` |
| Railroads and rail freight | `references/sectors/rail-freight.md` |
| Exchanges, depositories, clearing, rating agencies, payment networks | `references/sectors/exchanges-payments.md` |
| Semiconductors, fabs, equipment, capital-intensive hardware | `references/sectors/semiconductors.md` |

If none fits, use `references/02-core-factors.md` with the generic ratio set, say so in the report, and check which standard metrics are meaningful for that business model. Market-specific sector conventions are in the market appendices.

## Scoring in one paragraph

Eight categories with default weights: business quality 15%, profitability 20%, earnings quality 15%, balance sheet 12%, growth 12%, governance 10%, valuation 10%, risk 6%. Each metric scores 0-10 against its sector band (anchors poor 2.5, average 5, good 7.5, excellent 10), a supplied peer set (percentile) or the company's own history. Missing categories are dropped and weights renormalised, never scored as zero; below 70% category coverage the composite is "indicative only". Gates cap or void the composite instead of being averaged in: going-concern doubt, adverse or disclaimer opinion, active fraud investigation and payment default veto it; a qualified opinion, cumulative cash flow below half of profit over 3+ years and heavy pledging cap it at 4.0; other findings cap it between 4.5 and 6.5. Presets: default, quality_compounder, deep_value, income, forensic. Grades: 8.5+ exceptional, 7.5 strong, 6.5 above average, 5.5 average, 4.5 below average, 3.5 weak, below that poor; differences under 0.5 are noise. Always state which gates were checked.

## Bundled scripts

| Script | Stage | Run |
|---|---|---|
| `scripts/verify_data.py` | 1 | Intake gate: provenance, source tier, cross-source divergence (warn > 2%, error > 10%), basis and unit mixing, period alignment, recency. `--template`, `--example`, `--json` |
| `scripts/ratios.py` | 4 | Full ratio set from raw line items: growth, margins, returns, 3- and 5-step DuPont, ROIIC, leverage, liquidity, working capital, cash quality, per-share, EV bridge, quality warnings. `--example`, `--sector` |
| `scripts/valuation.py` | 6 | EV bridge, trailing multiples, reverse-DCF implied growth, two-stage DCF, scenario table. `--template`, `--example` |
| `scripts/score.py` | 8 | Sector-relative scorecard with gates; `--list-sectors`, `--explain gates`, `--preset`, `--weight cat=value`, segmented input. Bands in `scripts/benchmarks.json` are editable defaults; peer data overrides them |
| `scripts/lint_report.py` | 10 | Report linter: recency statement, data-quality note, basis and units, bear case, invalidation triggers, disclaimer, gate disclosure, figure-sourcing ratio (target 60%+), placeholders, advice phrasing |
| `scripts/edgar_fetch.py` | 1 | US SEC lookups: ticker to CIK, recent filings with document URLs, XBRL concept series. `--selftest` runs offline |

Exit codes: verify_data and lint_report return 1 on error-level findings; treat that as blocking.

## Output contract

1. **The report**, structured per `references/12-report-template.md`: verdict and key risks first, recency statement, data-quality note (sources by tier, as-of dates, estimates, gaps), business, sector classification and suppressed metrics, situation, scorecard with gate disclosure, core analysis, peers, valuation with the reverse-DCF claim, red flags and governance, a real bear case, invalidation triggers, disclaimer.
2. **The scorecard**: category scores with weights shown, the composite, the inputs behind each score, and the gates checked.

## Verification

- `verify_data.py` on the final intake: no error-level findings; the recency line is in the report.
- `lint_report.py` on the report: overall PASS (or PASS-WITH-WARNINGS with each warning addressed).
- Every headline figure (revenue, profit, debt, equity, operating cash flow, share count) cites a Tier 1-3 document and period; spot-check three figures back to the page.
- Valuation: the reverse-DCF implied growth is stated and compared with the company's own record; two methods reconciled within 30% or the gap explained.
- Scorecard: weights shown, gates listed as checked, coverage stated.
- Deep dive: challenge pass run in a separate context and its dispositions recorded.

## Pitfalls

- Judging a bank, insurer, REIT or miner on generic ratios.
- Inventing or interpolating a number instead of writing "not available".
- Averaging a disqualifying red flag into a composite instead of letting a gate cap or void it.
- Citing an aggregator figure as the source.
- Missing a quarter that was already published: the recency gate exists because this happens.
- Comparing across sectors, accounting regimes or misaligned fiscal years.
- Running every reference on every company: three or four factors usually decide the outcome (moat direction, returns on incremental capital, cash following profit, what the price already assumes); the rest makes sure nothing disqualifying was missed.
- Presenting research as advice, or giving tax advice in the market-mechanics section.
- Declining is a valid answer: if the business cannot be understood from the available information, say so.

## References

Read individually, as needed.

| File | Use it for |
|---|---|
| `references/01-data-sourcing.md` | Source hierarchy, where the data lives, verification protocol, units, fiscal alignment, restatements |
| `references/02-core-factors.md` | Business, moat, industry, growth, reinvestment |
| `references/03-earnings-quality.md` | Income statement and earnings quality |
| `references/04-balance-sheet-and-cashflow.md` | Solvency, liquidity, working capital, cash generation |
| `references/05-returns-and-dupont.md` | ROIC, ROCE, ROE, DuPont, incremental returns |
| `references/06-valuation.md` | Methods, EV bridge, WACC, reverse DCF, scenarios |
| `references/07-forensic-red-flags.md` | Manipulation and fraud detection |
| `references/08-governance.md` | Management, controlling shareholders, board, auditors, related parties |
| `references/09-risk-and-macro.md` | Company, macro, regulatory, ESG and tail risks |
| `references/10-peer-set.md` | Defensible peer sets |
| `references/11-scoring-rubric.md` | The scoring method and gates |
| `references/12-report-template.md` | The output structure |
| `references/13-situations.md` | Cyclicals, turnarounds, holding companies, recent IPOs, state-owned, controlled companies |
| `references/14-accounting-comparability.md` | IFRS and US GAAP differences, leases, restatements, normalisation |
| `references/15-document-diligence.md` | Annual report, auditor's report, transcripts, rating rationales, offer documents |
| `references/16-market-mechanics-and-tax.md` | Tradeability, dilution map, supply calendar, holder-level frictions |
| `references/17-process-and-epistemics.md` | Circle of competence, falsification, base rates, the price layer |
| `references/18-forensic-mode.md` | Forensic runbook and verdict scale |
| `references/19-ipo-mode.md` | Not-yet-listed companies, seller motive, the price band |
| `references/20-challenge-pass.md` | Adversarial review before delivery |
| `references/21-data-integrity-tools.md` | How and when to run the intake gate and the linter |
| `references/filings-access.md` | US SEC EDGAR access chain and the bundled client |
| `references/filing-signals.md` | Risk-factor drift, event filings, insider and holder activity |
| `references/management-credibility.md` | Promise versus delivery, capital-allocation record, integrity veto |
| `references/valuation-traps.md` | Ten checks before calling a stock cheap |
| `references/private-company-dd.md` | Diligence meeting preparation |
| `references/staged-report.md` | Long staged reports, earnings updates, freshness gate |
| `references/markets/README.md` | Market appendices and how to add one (`india.md`, `us.md`) |
| `references/sectors/_index.md` | Sector router with sub-sector guidance |
