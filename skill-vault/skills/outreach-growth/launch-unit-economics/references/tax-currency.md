# Tax and currency

`scripts/money.py` is the single source of this contract. The tables here are starting points written on 2026-10-21 from rates published up to that date. Rates change: confirm every rate on the official source before money moves. Every output carries `tax.as_of` and a "confirm the rate" note.

## Currency

| `currency` | Meaning |
|---|---|
| `TRY` | Turkish lira. Format `₺12.345,67`. |
| `USD` | US dollar. Format `$12,345.67`. |
| `auto` | Market `TR` gives `TRY`, any other market gives `USD`. Needs `market`. |

Other currencies are refused. JSON numbers stay raw with `currency` beside them; only `numbers.md` is formatted.

## Tax object

```json
{"kind": "KDV|VAT|sales_tax|none", "rate": 0.20, "price_includes_tax": true, "as_of": "YYYY-MM-DD", "note": ""}
```

- Net price = `price / (1 + rate)` when the price includes tax, otherwise the price itself.
- Revenue, contribution and margin use the net price. Tax collected is a separate line (`unit.tax_collected`), never revenue.
- Variable costs are entered without recoverable KDV or VAT. If a cost line includes it, set `cost_includes_tax: true` (and `tax_rate` when it differs from the sales rate); the tool backs it out. Under `sales_tax` or `none`, input tax is not recoverable: enter the cost as paid; the tool keeps it and flags the line.

## Turkey: KDV

| Rate | Use |
|---|---|
| 0.20 | General rate (default): everything not on list (I) or (II). as_of 2026-10-21, GIB consolidated rate decree art. 1(1)(a), raised from 18% by Presidential Decree 7346 from 2023-07-10. |
| 0.10 | List (II). Includes item B-24: food and drink service in cafes, coffee houses, tea gardens, patisseries, restaurants, kebab shops and places that sell meals packaged (takeaway, delivery). The alcoholic-drink share of the bill is 20%, and bars, gazinos, discos, taverns and similar venues stay at 20%. as_of 2026-10-21, GIB consolidated rate decree, list (II) B-24. |
| 0.01 | List (I). Includes many basic food goods sold as goods (for example tariff chapters 07 to 11: vegetables, fruit, coffee, tea and spices, cereals, flour; also bread). Check the product's tariff position on the list. as_of 2026-10-21, GIB consolidated rate decree, list (I) A. |

- B2C prices are quoted KDV included (`price_includes_tax: true`); B2B prices KDV excluded.
- Any other KDV rate is accepted (exemptions exist) but flagged.
- A sale of food as goods (for example a counter with no seating selling packaged products) can fall on the goods rate instead of the B-24 service rate; ask an accountant. teyit edilemedi (2026-10-21) on an official source; secondary commentary only.
- No change to the 20%, 10% and 1% rates was found for 2025 or 2026 (checked 2026-10-21); the last structural change in the consolidated text is Decree 9126 (2024, some list (II) goods).
- Payroll lines should include employer SGK; that is a cost estimate, not a tax setting here.

## EU and UK: VAT

The rate comes from the user (`tax.rate`); without it the tool refuses. B2C prices include VAT; B2B cross-border is priced net (`segment: "B2B"`): for services the business customer pays VAT in its own country by reverse charge; for goods to a customer with a valid EU VAT number the supplier does not charge VAT and the buyer declares it at its home rate. Exceptions exist. as_of 2026-10-21, Your Europe "Cross-border VAT" (last checked 2026-07-13). Standard rates below; reduced rates exist in most countries.

| Market | Standard | Market | Standard |
|---|---|---|---|
| AT | 0.20 | IE | 0.23 |
| BE | 0.21 | IT | 0.22 |
| BG | 0.20 | LT | 0.21 |
| CY | 0.19 | LU | 0.17 |
| CZ | 0.21 | LV | 0.21 |
| DE | 0.19 | MT | 0.18 |
| DK | 0.25 | NL | 0.21 |
| EE | 0.24 | PL | 0.23 |
| ES | 0.21 | PT | 0.23 |
| FI | 0.255 | RO | 0.21 |
| FR | 0.20 | SE | 0.25 |
| GR | 0.24 | SI | 0.22 |
| HR | 0.25 | SK | 0.23 |
| HU | 0.27 | GB (UK) | 0.20 |

All 27 EU rows: as_of 2026-10-21, Your Europe VAT rates table (European Commission, last checked 2026-07-13); every row matches. The Commission lists Greece as `EL`; the tool uses `GR`. Recent standard-rate rises already in the table: FI 0.255 (from 2024-09-01), SK 0.23 (from 2025-01-01), EE 0.24 (from 2025-07-01), RO 0.21 (from 2025-08-01). No EU standard-rate change in 2026 was found. GB row: as_of 2026-10-21, GOV.UK "VAT rates" (20% since 2011-01-04).

## United States: sales tax

- No federal sales tax; state, county and city rates stack. Five states have no statewide sales tax: Alaska, Delaware, Montana, New Hampshire and Oregon. Alaska localities still levy local sales tax (average about 1.82%), and some of the five have narrower taxes (for example New Hampshire meals and rooms tax). as_of 2026-10-21, Tax Foundation "State and Local Sales Tax Rates, Midyear 2026" (as of 2026-07-01).
- Default `rate: 0`, prices tax excluded. If the business collects sales tax, enter the combined rate for the selling location; it only adds the `tax_collected` line, the net price stays the same.
- Collection duty depends on nexus (physical presence or economic thresholds) and marketplace rules. Ask an accountant.

## Other markets

`kind: "none"`, rate 0, with a note to confirm local rules. Give a `tax` object to override.

## FX

```json
{"USD_TRY": 41.5, "as_of": "YYYY-MM-DD", "source": "bank rate on the day"}
```

The 41.5 above and in `assets/example.tr.json` is an illustrative number for the example only, not a market rate. Enter your bank's rate on the day, with its `as_of` date and source.

- Any cost line may carry its own `currency`. When it differs from the sales currency and `fx` is missing, the tool refuses: no rate is ever guessed.
- `as_of` and `source` are recorded; a missing `as_of` is flagged.
- Sensitivity adds `fx +15%` (foreign-currency cost lines 15% dearer) only when currencies are mixed.

## Imports

For imported goods or equipment, the cost line should be the landed cost: purchase price, freight, insurance, customs duty, any special consumption tax and non-recoverable charges. Compute it with the customs and landed-cost method (`anthropic-skills:gumruk-maliyet` when installed, or the library's customs method), then enter the result per unit with `source: "quote"`. Import KDV is usually recoverable, so leave it out of the cost unless the business cannot deduct it.

## Kaynaklar ve teyit (2026-10-21)

Teyit tarihi 2026-10-21. Not tax or legal advice: confirm with an accountant before money moves.

- KDV 20%, 10%, 1% and list (II) B-24 food and drink service: GIB, consolidated "Mal ve hizmetlere uygulanacak KDV oranlari" decree text (includes Decree 7346 and Decree 9126), https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fkdv-oranlari.pdf
- Decree 7346 (Resmi Gazete 2023-07-07, no. 32241, in force 2023-07-10): PwC Turkey bulletin "KDV Oranlarinda Degisiklik", https://www.pwc.com.tr/tr/hizmetlerimiz/vergi/dolayli-vergi/bultenler/kdv-otv-bultenleri/2023/kdv-oranlarinda-degisiklik.html
- No 2026 KDV rate change: no Resmi Gazete decree found; secondary reports of a March 2026 Ministry of Treasury and Finance statement denying a rate rise. Checked 2026-10-21.
- EU standard VAT rates: Your Europe, "VAT rules and rates" (last checked 2026-07-13), https://europa.eu/youreurope/business/taxation/vat/vat-rules-rates/index_en.htm
- EU B2B cross-border: Your Europe, "Cross-border VAT" (last checked 2026-07-13), https://europa.eu/youreurope/business/taxation/vat/cross-border-vat/index_en.htm
- UK VAT 20%: GOV.UK, "VAT rates", https://www.gov.uk/vat-rates
- US states without statewide sales tax: Tax Foundation, "State and Local Sales Tax Rates, Midyear 2026", https://taxfoundation.org/data/all/state/2026-sales-tax-rates-midyear/
