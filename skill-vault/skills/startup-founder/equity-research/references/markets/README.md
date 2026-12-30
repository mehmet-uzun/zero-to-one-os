# Market appendices

The references in this method are written to be market-neutral: they describe what to look for and why. Every listing market adds its own regulators, filing formats, units, fiscal calendar, ownership conventions and disclosure rules. Those live here, one appendix per market, so the main text does not have to pretend one country's rules are universal.

## Available appendices

| File | Covers |
|---|---|
| [india.md](india.md) | Indian listed companies: data sources and portals, annual-report contents map, statutory auditor annexure, surveillance and delivery data, market-specific notes moved out of every core reference and sector playbook |
| [us.md](us.md) | US registrants and US-listed foreign issuers: EDGAR forms, 10-K contents map, pointers for other markets' primary sources |

Scripted US filing access: `../filings-access.md` and `../../scripts/edgar_fetch.py`. Where the main text still uses a market's term inline (for example a local accounting-standard number next to its IFRS equivalent), it is an illustration of the general point, not a rule for other markets.

## Applying an appendix

1. At Stage 0, record the listing market(s), reporting currency, unit convention and fiscal year end.
2. Read the appendix for that market before Stage 1; use its source list and contents map to plan document acquisition.
3. Use the main references for method; take thresholds, forms and local rules from the appendix, and verify any rule that may have changed (state the date checked).
4. For a dual-listed company, use the primary listing's appendix for disclosure and note where the second market's rules differ (governance, reporting frequency).

## Writing an appendix for a new market

Create `<market>.md` with these sections, each citing official sources and the date checked:

1. **Where the data lives**: company registry, securities regulator, exchange announcement system, filing formats and names, transcript availability, rating agencies' public rationales.
2. **Annual report contents map**: the legally required sections in order, with what each contributes (in the style of the India and US maps).
3. **Units, currency and calendar**: numbering conventions, presentation scales, fiscal year conventions, interim reporting frequency and whether interim reports are audited or reviewed.
4. **Accounting**: local GAAP or IFRS variant, known differences that break comparability (leases, development costs, revaluation, exceptional items, segment rules).
5. **Ownership and governance**: controlling-shareholder disclosure, pledges or encumbrance, board-independence rules, related-party approval rules, auditor rotation and resignation disclosure.
6. **Market mechanics**: settlement cycle, price bands and surveillance regimes, free-float and foreign-ownership limits, index providers and review calendars, takeover and delisting rules.
7. **Sector specifics**: regulators and conventions per sector playbook where they differ (banking supervision metrics, insurance solvency regime, tariff regulators, concession frameworks).
8. **Terminology map**: local terms to the method's neutral terms.

| Neutral term in this method | India term | US term |
|---|---|---|
| Controlling shareholder | Promoter | Controlling stockholder / founder |
| Earnings call | Concall | Earnings call |
| Continuous-disclosure filing | Exchange intimation under listing regulations | Form 8-K |
| Statutory auditor annexure | CARO report | (none; ICFR opinion in the 10-K for larger filers) |
| Offer document | DRHP / RHP | S-1 / F-1, 424B prospectus |
| Shareholding disclosure | Quarterly shareholding pattern | 13D/13G, 13F, proxy beneficial-ownership table |
