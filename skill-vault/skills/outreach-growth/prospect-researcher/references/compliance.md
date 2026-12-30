# Prospecting compliance

Read before every run. Operational guidance, not legal advice; for high-volume programs or recipients in the EU, UK, Canada or Turkey, have the setup reviewed by counsel.

## Guardrails (every branch)

1. **No bulk scraping** of professional networks, map platforms, review sites, paywalled sites or rate-limited APIs. The browser and fetch tools are for assisted research on individual pages. A map platform's official places API, used within its terms, is the accepted route for business listings (see Platform terms).
2. **No CAPTCHA, login wall or bot-protection bypass.** Work with what is publicly visible.
3. **Public business contact channels only**: generic business addresses (info@, hello@, contact@) and named-role addresses published on the business's own site. Personal or private addresses need a lawful basis such as an existing relationship or opt-in.
4. **Capture source URL and date for every contact.** Outreach compliance and data-subject requests depend on this lineage.
5. **No reselling or publishing extracted data.** Building a list for the user's own outreach is fine; productizing it is not.
6. **Rate-limit yourself** even on public sources; space requests.
7. **No breached, leaked or unprovenanced data**, no list brokers without source lineage. Licensed B2B data providers used within their terms and with a lawful basis are fine.
8. **Never target or infer sensitive traits**: health, financial hardship, political views, sexuality, religion, ethnicity, union membership, family situation; not even when a public post reveals them.

## United States: CAN-SPAM (applies at send time)

The list build matters because you must be able to show where every address came from, the sender and subject must not mislead, and opt-outs must be honored within 10 business days and tracked.

## EU and UK: GDPR (and UK GDPR with PECR)

Applies when the recipient is in the EU or UK and you process personal data, which includes a business email tied to a named person.

Lawful basis for cold B2B outreach is usually **legitimate interest**, which requires: the person's business role makes the offer relevant, the data came from a public business-context source, a clear opt-out is offered, and the balancing test is written down. Consent is rarely available before first contact; an existing customer relationship covers customers only.

Obligations: record source, date and lawful basis per contact; be able to disclose, correct or delete on request; include a privacy notice and opt-out in the first message; keep data no longer than needed.

Disqualifies a list: scraped professional-network data, broker lists without provenance, guessed "anyone at this domain" addresses sent without verification.

## Canada: CASL

Requires express consent, or implied consent: an existing business relationship within 24 months, or an address conspicuously published on the company's own site for business contact, with no statement refusing messages and an offer relevant to the person's role. Every message needs sender identification, a mailing address and an unsubscribe mechanism.

## Turkey: Law 6563 and KVKK

Commercial electronic messages need prior consent by default; messages to merchants and tradespeople are an exception, but their right to refuse must work and be honored. Check whether the national message management system (IYS) applies to the sender. Marketing voice calls are commercial electronic messages too, under the same rules as email and SMS. KVKK governs collecting and storing the contact data: record the source and purpose, keep only what is needed, honor deletion requests. A sole trader's mobile number is personal data, even when it appears in a business listing.

## Platform terms

- **Professional networks**: reading profiles as a research tool is fine; scraping at any scale breaks the terms and gets accounts banned permanently. Databases that claim overlapping data have their own sourcing; check it before assuming compliance. In-platform messages follow the platform's own messaging rules.
- **Map platforms**: bulk extraction from the map site and storing scraped listing data are prohibited. Use them to find a business, then take the data you keep from the business's own website. For a list at scale, use the official places API instead of a scraper: request only the fields you need, keep only the place ID long term, keep other returned content no longer than the API terms allow (at most 30 days), and show the required attribution wherever it is displayed. Method: the data collection specialist recipe, [places-api.md](../../../scraping-veri/data-collection-specialist/references/places-api.md).
- **Data providers**: contracts usually allow use for your own outreach and forbid resale, downstream sharing and public display. Read the contract.
- **Funding databases**: free tiers are often read-only for personal use; broader use needs a paid tier.
- **Fetch and crawl tools**: fine on an individual business's own website found through manual discovery; not on the platforms that host prospects.

## Anti-patterns

1. Bulk-scraping networks, map platforms or review sites.
2. Buying lists without provenance (you inherit their legal exposure and spam traps).
3. Guessing addresses and sending unverified (bounces over 2% damage reputation; a fabricated address has no legitimate-interest basis).
4. Harvesting personal free-mail addresses from public profiles.
5. Keeping prospect data forever.
6. Skipping lawful-basis documentation.
7. Reselling or sharing lists.
8. Bypassing CAPTCHAs or login walls.

## Audit checklist (before the list goes to outreach)

- [ ] Every contact has a source URL and collection date
- [ ] Nothing sourced from scraped network data or bulk map extraction
- [ ] No map-platform listing data retained beyond the official API terms (place IDs only; nothing scraped)
- [ ] Lawful basis documented (legitimate-interest note for B2B)
- [ ] Addresses verified for deliverability before any send
- [ ] Personal free-mail addresses flagged or excluded
- [ ] Data-provider terms permit this use
- [ ] Retention plan (when the list is deleted)
- [ ] First outreach will carry sender identity, an opt-out and a privacy notice (the cold outreach skill handles the copy)
- [ ] List cleaned against the shared suppression list (`scripts/suppress_leads.py`) and lineage recorded for approved leads (`--write-lineage`)
