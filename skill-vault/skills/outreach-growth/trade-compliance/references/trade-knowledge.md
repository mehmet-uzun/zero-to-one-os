# Trade compliance reference knowledge

Orientation material for the `trade-compliance` skill. Figures, deadlines and list names below change; confirm each against the official current source and record the access date before relying on it (Hard rule 1 in `SKILL.md`).

## Contents

- [Tariff structure](#tariff-structure)
- [Documentation requirements](#documentation-requirements)
- [Incoterms 2020](#incoterms-2020)
- [Duty relief and preference](#duty-relief-and-preference)
- [Restricted party and sanctions lists](#restricted-party-and-sanctions-lists)
- [Export control](#export-control)
- [Regional notes](#regional-notes)
- [Penalties, disclosure and record-keeping](#penalties-disclosure-and-record-keeping)

## Tariff structure

- The Harmonized System (HS) is the 6-digit international nomenclature maintained by the WCO: 2 digits for the chapter, 4 for the heading, 6 for the subheading.
- National extensions add digits:

| Jurisdiction | National line |
|---|---|
| US | 10-digit HTSUS for imports; 10-digit Schedule B for exports |
| EU | 8-digit Combined Nomenclature (CN); 10-digit TARIC with measures |
| UK | 10-digit commodity codes under the UK Global Tariff |
| Türkiye | 12-digit GTİP, built on the 8-digit CN |
| China | 10-digit tariff code, extended with supplementary digits on declarations |

- The HS is amended on a roughly five-year cycle. Confirm which edition the jurisdiction applied on the entry date, and use correlation tables when an older ruling cites a code that has since changed.
- Classification is always decided at 6 digits first (GRI 1 to 5), then within the subheading (GRI 6), then at the national line under national notes.

## Documentation requirements

**Commercial invoice.** Seller and buyer names and addresses, a description sufficient for classification, quantity, unit price, total value, currency, Incoterm with named place, country of origin, payment terms. US invoice content rules: 19 CFR 141.86. Undervaluation creates penalty exposure (US: 19 USC 1592).

**Packing list.** Weight and dimensions per package, marks and numbers matching the bill of lading, piece count. A mismatch with the physical count triggers examination.

**Proof of origin** (form depends on the agreement or scheme):
- USMCA: a certification of origin with no prescribed form but with minimum data elements set by the agreement.
- EU preferential trade: EUR.1 movement certificate or an origin declaration or statement on origin, depending on the agreement and value.
- EU GSP: statements on origin by exporters registered in the REX system (replaced the old Form A).
- UK-EU Trade and Cooperation Agreement: statement on origin on a commercial document, or importer's knowledge.
- EU-Türkiye customs union: A.TR movement certificate, which proves free-circulation status, not origin. Products outside the customs union scope (basic agricultural products, coal and steel) use EUR.1 under the separate preferential arrangements.

**Bill of lading or air waybill.** An ocean bill of lading is title to the goods, contract of carriage and receipt; an air waybill is non-negotiable. Both must match the commercial invoice. Carrier notations such as "said to contain" or "shipper's load and count" limit carrier liability and affect customs risk scoring.

**US Importer Security Filing (ISF 10+2).** Due 24 hours before loading at the foreign port. Ten importer elements (manufacturer, seller, buyer, ship-to party, country of origin, HS-6, container stuffing location, consolidator, importer of record number, consignee number) and two carrier elements. Late or inaccurate filings draw liquidated damages per violation and raise examination probability.

**US entry summary (CBP Form 7501).** Filed within 10 working days of entry. It carries classification, value, duty rate, origin and preference claims and is the legal declaration: errors here create penalty exposure.

## Incoterms 2020

Incoterms allocate costs, risk and tasks between seller and buyer. They are contract terms, not law, and apply only when the contract incorporates them with the edition and a precise named place.

| Rule | Mode | Key point for compliance |
|---|---|---|
| EXW | Any | Buyer handles export clearance, which a foreign buyer often cannot do in the seller's country. Rarely right for international sales. |
| FCA | Any | Seller delivers to the buyer's carrier and clears export. The 2020 edition lets the buyer instruct its carrier to issue an on-board bill of lading to the seller, useful for letters of credit. Preferred over FOB for containers. |
| CPT / CIP | Any | Risk passes at the first carrier, seller pays carriage to destination. CIP now requires all-risks cover (Institute Cargo Clauses (A)). |
| DAP | Any | Seller bears risk and cost to destination, excluding import clearance and duties. |
| DPU | Any | Seller delivers unloaded at the named place (replaced DAT in 2020). |
| DDP | Any | Seller bears everything including import duties and taxes; must be importer of record or use a non-resident importer arrangement. Duties and post-import costs inside the price must be identified so they can be deducted from transaction value. |
| FAS / FOB / CFR / CIF | Sea and inland waterway only | Risk passes alongside or on board the vessel; wrong for containerised cargo handed over at a terminal. |

**Valuation impact.** The Incoterm shapes the invoice, but customs value follows the importing regime: the US generally excludes international freight and insurance from transaction value, the EU generally includes transport and insurance to the place of entry into the Union. A clear commercial term can still produce a wrong duty calculation if this is missed.

**Common misunderstandings.** Incoterms do not transfer title (the sales contract and applicable law do). They do not cover payment, dispute resolution or remedies.

## Duty relief and preference

**FTA rules of origin.** Every agreement sets product-specific rules: tariff shift, regional value content, specific processes, or combinations. Examples of rule locations: USMCA product-specific rules annex; UK-EU TCA product-specific rules annex with "wholly obtained" and "sufficient processing" concepts; RCEP common rules for its parties with cumulation. Always read the current annex text for the heading.

**Regional value content (RVC), USMCA-style formulas:**

```
Transaction value method:  RVC = (TV - VNM) / TV x 100
Net cost method:           RVC = (NC - VNM) / NC x 100

TV  = transaction value of the good
NC  = net cost (excludes sales promotion, marketing, royalties, shipping and packing, non-allowable interest)
VNM = value of non-originating materials
```

The net cost method often gives a higher RVC when margins are thin because the excluded costs leave the denominator. Other agreements use build-down, build-up or maximum non-originating content formulas; use the one the agreement names.

**Cumulation.** Bilateral (materials from the partner count as originating), diagonal (materials from several agreement parties), full (processing done in a partner counts). Which applies depends on the agreement.

**Zones and special procedures.**
- US Foreign Trade Zones: goods admitted are outside US customs territory. Duty deferral until entry into commerce, inverted tariff relief (pay at the finished-product rate when lower than component rates), no duty on waste or scrap, none on re-exports. Zone-to-zone transfers keep status.
- Elsewhere: customs warehousing, inward processing (Türkiye: dahilde işleme rejimi), outward processing and free zones offer comparable deferral or relief under conditions that differ by regime.

**Temporary admission.**
- ATA Carnet: professional equipment, commercial samples, exhibition goods enter duty-free in participating countries; check the current country list and permitted uses.
- US temporary importation under bond (Chapter 98): export within 1 year, extendable up to 3 years in total. Failure to export means duty plus liquidated damages under the bond.

**US duty drawback.** Refund of up to 99% of duties on imported goods that are later exported or destroyed. Types: manufacturing drawback (imported materials used in exported products), unused merchandise drawback (exported in the same condition), substitution drawback (commercially interchangeable goods; after the 2016 reform, substitution is by classification and no longer needs entry-to-export matching). Claims must be filed within 5 years of import.

## Restricted party and sanctions lists

Confirm current list names, scope and authoritative publisher before each screening program review.

| Jurisdiction | Lists to cover |
|---|---|
| US | OFAC Specially Designated Nationals (SDN); OFAC non-SDN lists (including sectoral and menu-based sanctions); BIS Entity List; BIS Denied Persons List; BIS Unverified List; BIS Military End-User List. The government Consolidated Screening List combines several of these. |
| EU | EU consolidated list of persons subject to financial sanctions |
| UK | UK sanctions list published by the government; confirm which UK list is the current authoritative source |
| UN | UN Security Council consolidated list |
| China | Unreliable Entity List; export control control lists |
| Others | National implementation of UN listings and any autonomous national lists in each jurisdiction touched |

**Coverage.** All parties: buyer, seller, consignee, end user, freight forwarder, banks, intermediate consignees. Ownership matters: under several regimes an entity owned 50% or more by listed persons is treated as listed even when it is not named; check the ownership rule of each regime.

**False positives.** Most hits are false positives. Adjudicate with exact versus partial name match, address correlation, date of birth for individuals, country nexus and alias analysis, and document the rationale for every hit: auditors ask.

## Export control

- Classify the item under the export control list of the exporting jurisdiction (US: ECCN under the EAR Commerce Control List, or USML category under ITAR; EU: Annex I of the Dual-Use Regulation (EU) 2021/821; national lists elsewhere). Many lists derive from multilateral regimes, so control numbers often align across jurisdictions.
- Item-based military controls attach to the item itself; dual-use controls depend on the item plus destination, end user and end use. Catch-all clauses can require a licence for an uncontrolled item when the end use is sensitive.
- When it is unclear which regime controls an item, request a formal jurisdiction determination before export. Exporting under the wrong regime is a violation of both.
- Re-exports and transfers: some regimes follow the item after export (US de minimis content and foreign direct product rules). Check before a foreign affiliate re-exports.
- Screening (above) and end-use red flags (in `SKILL.md`) are part of every export-control determination.

## Regional notes

**US (CBP).** Centers of Excellence and Expertise specialise by industry. Trusted trader programs: C-TPAT (supply chain security) and the Trusted Trader program combining security and trade compliance. ACE is the single window for import and export data. Focused Assessment audits target specific compliance areas; a prior disclosure filed before the audit starts matters most.

**EU customs union.** Common External Tariff applies uniformly. The Union Customs Code (UCC) governs since 2016. Authorised Economic Operator status: AEOC (customs simplifications) and AEOS (security). Binding Tariff Information (BTI) is valid for 3 years and binds both holder and authorities.

**UK.** The UK Global Tariff replaced the EU tariff. The Windsor Framework gives Northern Ireland goods dual status. The Customs Declaration Service (CDS) replaced the previous system. Zero-tariff treatment under the UK-EU TCA needs the goods to be originating (wholly obtained or sufficiently processed in the UK or EU).

**China.** China Compulsory Certification (CCC) is required for listed product categories before import. Cross-border e-commerce uses distinct clearance trade modes (for example 9610, 9710, 9810). The Unreliable Entity List and export control lists add screening obligations.

**Türkiye.** 12-digit GTİP national tariff lines on the CN base. The EU-Türkiye customs union covers industrial goods and processed agricultural products (A.TR certificate for free circulation); basic agricultural products and coal and steel move under separate preferential arrangements (EUR.1). Binding tariff information can be requested from the customs administration. Verify scope, forms and current tariff on the official trade ministry source.

## Penalties, disclosure and record-keeping

**US penalty framework, 19 USC 1592 (statutory maximums; mitigation guidelines reduce assessed amounts):**

| Culpability | Maximum when duties were lost | Maximum when no duty loss |
|---|---|---|
| Negligence | Lesser of domestic value or 2x the lost duties | 20% of dutiable value |
| Gross negligence | Lesser of domestic value or 4x the lost duties | 40% of dutiable value |
| Fraud | Domestic value of the merchandise; criminal referral possible | Domestic value |

Negligence is the most common assessment. Gross negligence is harder to mitigate and needs evidence of systemic compliance measures. Fraud is rarely mitigated without extraordinary cooperation.

**US prior disclosure, 19 CFR 162.74.** Filed before CBP begins a formal investigation (or before the filer learns of one). Effect: negligence or gross negligence reduced to interest on the unpaid duties; fraud reduced to one times the lost duties. Content: the circumstances of the violation, the entries involved, the correct information, and tender of the unpaid duties (at filing or within the period CBP sets). Addressed to the CBP port or the Fines, Penalties and Forfeitures office with jurisdiction.

**Other regimes.** Export control and sanctions authorities (for example BIS and OFAC in the US) treat voluntary self-disclosure as a major mitigating factor under their own procedures. EU member states, the UK and Türkiye have national voluntary disclosure or correction routes with different effects; check each before deciding.

**Record-keeping.**
- US: 19 USC 1508 requires entry records to be kept 5 years from the date of entry. Failure to produce records in an audit allows an adverse inference: the authority can reconstruct value or classification unfavourably.
- EU: at least 3 years under the UCC; some member states require longer.
- Preference claims: retain origin support for the period the agreement sets (often 3 to 5 years).
- Screening records: at least 5 years, or longer where the sanctions regime requires.
