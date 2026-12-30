# California: CCPA as amended by the CPRA, and CPPA regulations

Cal. Civ. Code 1798.100 et seq. with the California Privacy Protection Agency (CPPA) regulations in Cal. Code Regs. tit. 11. Thresholds and penalty amounts are adjusted for inflation; quote current figures from the official text. Not re-checked against the official text during writing.

## Sources

| Provision | Official source | Accessed | Status |
|---|---|---|---|
| Civil Code Title 1.81.5 (1798.100-1798.199.100) | https://leginfo.legislature.ca.gov | not verified | in force |
| CPPA regulations (incl. risk assessments, cybersecurity audits, automated decision-making technology) | https://cppa.ca.gov | not verified | in force with phased dates |
| Data breach notice statute, Civil Code 1798.82 | https://leginfo.legislature.ca.gov | not verified | in force |
| Attorney General guidance | https://oag.ca.gov | not verified | non-binding guidance |

## Scope

A for-profit "business" doing business in California that meets one threshold: annual gross revenue above the inflation-adjusted amount; buys, sells or shares personal information of a set number of consumers or households; or derives a set share of revenue from selling or sharing personal information (1798.140(d)). "Consumer" means a California resident, including employees and business contacts.

## Roles

Business (decides purposes), service provider and contractor (process for the business under a compliant contract), third party (everyone else). Selling and sharing (cross-context behavioural advertising) are distinct defined terms.

## Lawful processing conditions

No lawful-basis system. Instead: notice at collection, purpose limitation to what a reasonable consumer would expect or compatible purposes (1798.100(c)), data minimisation and retention disclosure, and opt-out or opt-in rules for specific uses.

## Special categories

"Sensitive personal information" (1798.140(ae)): government identifiers, account log-in, precise geolocation, racial or ethnic origin, religious beliefs, union membership, contents of communications, genetic, biometric, health, sex life or orientation data, and others listed. Right to limit use and disclosure (1798.121). Minors: opt-in required before selling or sharing (parental consent below 13).

## Transparency

Notice at collection; privacy policy updated at least every 12 months; "Do Not Sell or Share My Personal Information" and "Limit the Use of My Sensitive Personal Information" links, or an alternative opt-out link; honour opt-out preference signals such as Global Privacy Control as valid requests.

## Data subject rights

Know and access (1798.100, .110, .115), delete (.105), correct (.106), opt out of sale and sharing (.120), limit sensitive PI (.121), no retaliation (.125). Response period and one extension: ledger key `ccpa` (1798.130(a)(2)). The regulations add acknowledgement and opt-out processing clocks, verification standards, request methods and authorised-agent rules; quote them before use.

## Records, registration and fees

Businesses over a volume threshold keep request metrics and publish them annually (regulations). Data brokers register with the CPPA and are subject to the deletion mechanism created for brokers.

## Risk assessment

The CPPA regulations require risk assessments for processing that presents significant risk (for example selling or sharing, processing sensitive PI, certain automated decision-making), cybersecurity audits for businesses meeting risk thresholds, and pre-use notices and opt-outs for some automated decision-making technology, each with phased compliance and submission dates. Quote applicability tests and dates from the regulation.

## Security and breach

Reasonable security; consumers have a private right of action for certain breaches of non-encrypted and non-redacted personal information caused by a failure of reasonable security (1798.150). Breach notices to residents and, above a size, to the Attorney General follow 1798.82; use incident-reporting-obligations for timing and recipients.

## Transfers

No destination-based restriction; contract terms with service providers, contractors and third parties are mandatory (`../dpa-clauses.md`).

## DPO or representative

No DPO requirement. Designate methods for submitting requests and responsible staff trained on the rules.

## Authority and enforcement

CPPA administrative enforcement and Attorney General civil enforcement; per-violation penalties with a higher tier for intentional violations and violations involving minors, adjusted for inflation; no general cure period.

## Differences that trip GDPR-trained teams

- Opt-out model for selling and sharing, plus preference signals that must be honoured automatically.
- Employees and B2B contacts are consumers.
- Contract content decides whether a vendor is a service provider or a third party, which changes whether a disclosure is a sale.
- 45-day clock with a single extension; separate, shorter clocks for opt-outs.

## To verify

- Current revenue threshold and penalty amounts (inflation adjustments).
- Phased compliance and submission dates for risk assessments, cybersecurity audits and automated decision-making rules.
- Other US state privacy laws in scope: add a file per state with this template.
