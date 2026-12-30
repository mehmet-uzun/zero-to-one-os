# Filings access: US SEC EDGAR

Use this when: the company files with the US SEC (domestic registrant or a foreign private issuer listed in the US) and you need the filing index, primary-document links or reported XBRL figures. For other markets, find the regulator's or exchange's own filing system (see `references/markets/README.md`); the same chain of identifier -> filing index -> primary document applies.

## The access chain

| Step | Endpoint (public, free, no key) | Keyed by | Returns |
|---|---|---|---|
| 1. Ticker -> CIK | `https://www.sec.gov/files/company_tickers.json` | full table | rows like `{"cik_str": 1234567, "ticker": "ACME", "title": "..."}` |
| 2. Filing index | `https://data.sec.gov/submissions/CIK##########.json` | 10-digit zero-padded CIK | company metadata (name, fiscal year end) and `filings.recent` as parallel arrays: `form`, `accessionNumber`, `filingDate`, `reportDate`, `primaryDocument` |
| 3. Reported figures | `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json` | 10-digit zero-padded CIK | `facts.us-gaap.<Concept>.units.<Unit>` -> points `{end, val, fy, fp, form, accn, filed, frame}` |
| 4. Primary document | `https://www.sec.gov/Archives/edgar/data/{CIK}/{accession}/{primaryDocument}` | un-padded CIK; accession with dashes removed | the filing itself (HTML) |

Identifier rules:

- **CIK**: numeric filer id. Steps 2 and 3 need it zero-padded to 10 digits (`1234567` -> `0001234567`); document URLs use it without leading zeros.
- **Accession number**: per-filing id, dashed form `0001234567-25-000001`; drop the dashes in the archive path.
- **Ticker**: case-insensitive; a ticker missing from the table usually means the issuer does not file with the SEC.

## Fair access

- Send a descriptive `User-Agent` containing a contact e-mail on every request; anonymous bursts get the source IP blocked.
- Stay well under about 10 requests per second: space requests at least 0.12 s apart.
- Fetch the ticker table once per session and reuse it.

## Bundled client

`scripts/edgar_fetch.py` (standard library, read-only, GET to the two SEC hosts only, enforces the User-Agent and spacing):

```bash
D=<directory of this skill>
export SEC_USER_AGENT="Your Name your@email.example"
python3 "$D/scripts/edgar_fetch.py" cik ACME
python3 "$D/scripts/edgar_fetch.py" filings ACME --form 10-K --limit 5
python3 "$D/scripts/edgar_fetch.py" filings ACME --form 8-K --limit 20
python3 "$D/scripts/edgar_fetch.py" facts ACME --concept Revenues --limit 8
python3 "$D/scripts/edgar_fetch.py" url 1234567 0001234567-25-000001 acme-20251231.htm
python3 "$D/scripts/edgar_fetch.py" --selftest      # offline checks, no network
```

Without the client, any web-fetch tool works: request the same URLs with the same User-Agent rule.

## Forms worth knowing

| Form | What it is | Cadence |
|---|---|---|
| 10-K / 10-Q | Annual / quarterly report: statements, MD&A, risk factors | Annual / quarterly |
| 8-K | Current report on a material event, classified by item number | Event-driven |
| DEF 14A | Proxy statement: pay, board, auditor fees, related-party transactions | Annual |
| 4 | Insider transaction | Within about 2 business days |
| SC 13D / 13G | Holder above 5%: activist or strategic (13D) vs passive (13G) | Event-driven |
| 13F-HR | Institutional holdings above the reporting threshold | Quarterly, about 45 days after quarter end |
| S-1 / F-1, 424B | IPO registration, prospectus | One-off |
| 20-F / 6-K | Foreign private issuer annual / current report | Annual / event-driven |
| NT 10-K / NT 10-Q | Late-filing notice: a red flag, read the stated reason | Event-driven |

## XBRL concepts

Concept names are exact and case-sensitive, and filers differ. If `Revenues` is empty, try `RevenueFromContractWithCustomerExcludingAssessedTax`. Common ones: `CostOfRevenue`, `GrossProfit`, `OperatingIncomeLoss`, `NetIncomeLoss`, `EarningsPerShareDiluted`, `Assets`, `Liabilities`, `StockholdersEquity`, `CashAndCashEquivalentsAtCarryingValue`, `LongTermDebtNoncurrent`, `NetCashProvidedByUsedInOperatingActivities`, `PaymentsToAcquirePropertyPlantAndEquipment`, `PaymentsForRepurchaseOfCommonStock`.

Use `fp` (`FY`, `Q1`-`Q4`) to separate annual from quarterly points, and `form` plus `accn` to cite the exact filing. XBRL is a convenience layer: when a figure carries weight, open the primary document and cite the statement page, because company extension tags and restatements can make a tag mean something other than the line item you expect.

## Pitfalls

- Treating a ticker that is not in the table as "no filings": it may file elsewhere (foreign issuer, OTC without SEC registration).
- Using the padded CIK in archive URLs, or keeping dashes in the accession path segment.
- Quarterly XBRL values for Q4 are often absent: Q4 = FY minus nine-month year to date, computed and labelled as such.
- Reporting lag: Form 4 about 2 business days, 13F about 45 days after quarter end; holdings may have changed since.
