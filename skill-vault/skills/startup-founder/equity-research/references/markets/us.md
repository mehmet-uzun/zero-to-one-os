# Market appendix: United States and other markets

Market appendix for US registrants and foreign companies with US listings, plus pointers for other markets. Scripted access to the US filing system is in `references/filings-access.md`. Figures and rules are indicative and dated: verify current rules before relying on any of them.

## Contents

- [Where the data lives: US and other markets](#where-the-data-lives-us-and-other-markets)
- [Annual report contents map: US 10-K](#annual-report-contents-map-us-10-k)

## Where the data lives: US and other markets

### 3. Global / US: where the data lives

**SEC EDGAR** is the primary source for US registrants and for foreign companies with US listings. Use full-text search and the company's filing index.

| Form | What it contains | Analytical use |
|---|---|---|
| 10-K | Annual report: audited statements, MD&A, risk factors, Item 1 business description, segment note, controls | The base document. Item 7 MD&A and the segment note carry most of the signal |
| 10-Q | Quarterly, unaudited, condensed | Trend within the year; note the comparatives are prior-year quarter, not sequential |
| 8-K | Material events: earnings release (Item 2.02), leadership change, acquisition, auditor change (Item 4.01), impairment (Item 2.06), covenant default | Timeline of events; the earnings press release is an 8-K exhibit |
| DEF 14A (proxy) | Executive compensation, incentive metrics, board composition, auditor fees, shareholder proposals, related-party transactions | Tells you what management is actually paid to maximize, often diverges from what they say on calls |
| Form 4 | Insider transactions within 2 business days | Insider buying/selling; distinguish open-market purchases from option exercises and 10b5-1 plan sales |
| SC 13D/13G, 13F | Large holders; institutional quarterly positions | Ownership concentration and activist presence |
| S-1 / F-1 | IPO registration | The global analogue of the DRHP |
| 20-F / 40-F | Foreign private issuers (annual), often IFRS | Non-US companies with US listings; note IFRS-GAAP reconciliation is no longer required |
| 6-K | Foreign private issuer interim reports | Quarterly data for 20-F filers, format varies by home market |
| NT 10-K / NT 10-Q | Late-filing notification | A material red flag; read the stated reason |

Also: **XBRL "Financial Statement Data Sets"** and the EDGAR company-facts JSON API give machine-readable tagged figures straight from filings, use them when you need many periods, but check the tag actually maps to the line item you think it does (companies use extension tags liberally).

**Non-US primary sources.** UK: Companies House plus the RNS regulatory news service. EU: national registries plus the issuer's own regulatory news; ESEF-tagged annual reports. Japan: EDINET and TDnet. Canada: SEDAR+. Australia: ASX announcements. Hong Kong: HKEXnews. Each has its own equivalent of "material event" filings, find it before concluding nothing happened.

**Company IR and annual reports (global).** Under IFRS, the annual report structure differs from the 10-K: strategic report, governance and remuneration report, then statements with notes. Segment reporting under IFRS 8 and ASC 280 both follow the "management approach", meaning segments reflect how the CEO sees the business, which is itself information, and which changes when management changes.

**Earnings call transcripts.** Company IR sites increasingly post them directly; otherwise use transcript providers. Same rule as India: the Q&A carries the signal. Track guidance given versus guidance delivered across four to eight quarters, this is the cheapest available test of management credibility.

**Other global.** Central bank and statistical agencies for macro inputs; industry regulators; global rating agency reports (summaries often free, full reports paywalled); bond prospectuses and covenant packages when leverage matters.

## Annual report contents map: US 10-K

#### US 10-K (SEC), item by item

| Item | Contains | What to pull |
|---|---|---|
| 1 Business | Model, products, customers, competition, seasonality, regulation | The business map and moat evidence |
| 1A Risk Factors | Legally-obliged risk admissions | Diff across years; a dropped risk is a disclosure choice (§3) |
| 1C Cybersecurity | Cyber-risk governance and material incidents | Incident history and board oversight |
| 2 Properties / 3 Legal Proceedings | Facilities; litigation | Owned-vs-leased footprint; material litigation (§5) |
| 5 Market / dividends / repurchases | Buybacks, dividends, equity-plan info | Capital returned, and at what prices |
| 7 MD&A / 7A Market risk | Management narrative; FX/rate/commodity exposure | Growth decomposition, guidance, hedging (§3) |
| 8 Financial statements & notes | Statements + full notes + segment | Same depth as the Indian notes above (§4-§7) |
| 9A Controls & Procedures | ICFR assessment | Material weakness, and whether a 404(b) auditor attestation exists at all (§8.6) |
| 10-14 (often via DEF 14A) | Directors/governance, **executive comp**, **security ownership**, **related transactions**, accountant fees | Governance, pay-for-performance, RPTs, auditor independence (§16) |
| 15 Exhibits | **Ex-21 subsidiaries**, material contracts, debt indentures | Group map and covenant packages |

For sectors where the standard set is replaced (banks, insurers, REITs, miners, pharma), the additional documents in §19 sit **alongside** this map, not instead of it.
