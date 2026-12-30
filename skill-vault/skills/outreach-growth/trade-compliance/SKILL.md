---
name: trade-compliance
description: "Customs and foreign trade compliance: HS tariff classification, customs valuation, origin and FTA eligibility, Incoterms risk transfer, restricted party and sanctions screening, export control. TR: gümrük uyumu, GTİP sınıflandırma, menşe, yaptırım taraması."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Trade compliance

Move goods across borders lawfully and at the lowest legitimate duty cost: classify under the General Rules of Interpretation in strict order, value under the six-method hierarchy, prove origin before claiming preference, screen every party before shipment, and escalate on fixed triggers instead of improvising.

## When to use

- Classifying goods under the HS and a national tariff line (US HTS or Schedule B, EU CN or TARIC, UK commodity code, Türkiye GTİP) for import or export.
- Determining customs value: Incoterm effect, related-party pricing, assists, royalties, freight and insurance.
- Checking origin and FTA or preference eligibility (tariff shift, regional value content, cumulation) and preparing the origin certification.
- Screening buyers, consignees, end users, forwarders and banks against restricted party and sanctions lists, and adjudicating hits.
- Export control questions: dual-use items, end-use and end-user red flags, which control regime applies.
- Preparing or checking entry documentation: commercial invoice, packing list, proof of origin, transport documents, advance security filings.
- Responding to a customs inquiry, audit, detention or penalty notice, or deciding whether to file a voluntary (prior) disclosure.

## When not to use

- Building a multi-framework management-system compliance program (ISO 27001, SOC 2, NIS2): `compliance-program`.
- Personal data protection or cross-border transfer of personal data: `privacy-compliance`.
- Reviewing or drafting the sales contract beyond its Incoterm clause: `contract-review`.
- Periodic performance and risk review of existing vendors: `vendor-risk-review`. Sanctions screening of a new or existing counterparty stays here.
- Anything that needs a binding ruling or legal opinion as the final output: this skill prepares the analysis; a licensed customs broker or trade counsel decides (Hard rule 4).

## Hard rules

1. **No rates, lists or rules from memory.** Duty rates, trade remedy (AD/CVD) measures, de minimis thresholds, sanctions and restricted party listings, FTA product-specific rules, penalty amounts and filing deadlines change often. Retrieve each from the official current source (national tariff database, the agreement's annex, the list publisher, the regulation text) and cite it with its access date. If no current source is reachable, say so and mark the figure `unverified`. Figures in this skill and its references are orientation only.
2. **Screening data stays local unless approved.** Party names, addresses and transaction details are not sent to a third-party screening service, API or general search engine without the user's explicit approval. Prefer the official list files, downloaded from the publisher and searched locally.
3. **No unresolved hit proceeds.** Never ship, pay or release while a screening hit is unresolved. Never block or clear a party on an unadjudicated hit either.
4. **Binding outcomes go to a professional.** Final classification disputes, ruling requests, prior or voluntary disclosures, penalty responses, licence determinations and any true-positive sanctions match are escalated to a licensed customs broker or trade counsel. Label the output as analysis, not a binding ruling or legal advice.
5. **Every determination leaves an audit record.** Classification rationale, valuation method, origin calculation and screening adjudication are recorded with the templates in [references/record-templates.md](references/record-templates.md). An undocumented decision is indefensible in an audit.

## Inputs

Collect before analysis; ask only for what is missing.

| Input | Why it is needed |
|---|---|
| Jurisdictions (export, transit, import) and direction | Rules, lists and tariff extensions differ |
| Full technical specification: materials with percentages, function, dimensions, intended use, datasheet or photos | Never classify from a product name |
| Bill of materials with origin, HS code and cost of each input | Tariff shift and regional value content |
| Price, currency, Incoterm with named place, related-party status, assists, royalties, commissions, packing, freight, insurance | Customs value |
| Every party: seller, buyer, consignee, intermediate consignee, end user, forwarder, banks | Screening coverage |
| Stated end use and end user | Export control and red flags |
| Shipment, entry and liquidation dates | Which rule version applies; claim and disclosure windows |

## Steps

1. **Scope and source.** Fix jurisdictions, direction, goods, parties and dates. Open the official current sources needed for this case and note access dates (Hard rule 1).
2. **Classify** with the classification decision logic below.
3. **Value** with the valuation hierarchy below, then apply the importing regime's freight and insurance rule.
4. **Check origin and preference** with the FTA qualification analysis below.
5. **Screen parties and check export control** with the screening hit protocol and the red flags below.
6. **Check documents.** Invoice, packing list, proof of origin, transport document and advance filings must agree with each other and with steps 2 to 5. Field lists: [references/trade-knowledge.md](references/trade-knowledge.md#documentation-requirements).
7. **Walk the escalation table.** If any trigger fires, stop and route it before continuing.
8. **Record and report.** Fill the record templates. Report the determination, rationale, sources with access dates, open questions, and what needs professional sign-off.

### Classification decision logic

Apply the General Rules of Interpretation (GRI) in strict order: never GRI 3 unless GRI 1 fails, never GRI 4 unless GRI 1 to 3 fail.

1. **Identify the good precisely.** Full technical specification: material composition, function, dimensions, intended use. Never classify from a product name alone.
2. **Determine Section and Chapter.** Use Section and Chapter notes to confirm or exclude. Notes override heading text.
3. **Apply GRI 1.** Read heading terms literally together with all relevant notes. If only one heading covers the good, classification is decided. GRI 1 settles most cases.
4. **If several headings remain,** apply GRI 2, then GRI 3 in sequence. For composite goods, decide essential character by the factor most relevant to the good: function, value, bulk, weight, or role in use.
5. **Validate at subheading level** (GRI 6, subheading notes first). Confirm the national tariff line (8, 10 or 12 digits) follows from the 6-digit determination.
6. **Check binding rulings** for the same or analogous goods: US CROSS, EU EBTI, WCO classification opinions, national binding tariff information. Existing rulings are persuasive even when not binding on you.
7. **Document the rationale:** GRI applied, headings considered and rejected, deciding factor, rulings consulted. This record is the defence in an audit.

| Rule | What it decides |
|---|---|
| GRI 1 | Terms of headings plus Section and Chapter notes |
| GRI 2(a) | Incomplete, unfinished, unassembled or disassembled articles go with the complete article if they have its essential character (a car body without engine is still a motor vehicle) |
| GRI 2(b) | A reference to a material extends to mixtures and combinations with other materials; goods of more than one material then go through GRI 3 |
| GRI 3(a) | Most specific description wins ("surgical gloves of rubber" beats "articles of rubber") |
| GRI 3(b) | Mixtures, composite goods and retail sets go by the component giving essential character (a gift set of perfume plus a small pouch is perfume) |
| GRI 3(c) | If 3(a) and 3(b) fail: the heading last in numerical order |
| GRI 4 | Goods not classifiable by GRI 1 to 3: heading of the most akin goods |
| GRI 5 | Cases, containers and packing: with or separately from contents, per the rule |
| GRI 6 | Subheading level: same principles within the heading; subheading notes take precedence |

### Valuation hierarchy

WTO Customs Valuation Agreement (GATT Article VII). Move to the next method only when the previous one cannot be applied, and record why it failed.

1. **Transaction value:** price actually paid or payable, plus additions (assists, royalties and licence fees that are a condition of sale, selling commissions, packing, resale proceeds accruing to the seller) and minus deductions (post-importation transport, assembly or maintenance, import duties and taxes, when separately identified). Used for most entries. Fails when a related-party relationship influenced the price, when there is no sale (consignment, lease, free goods), or when the sale has unquantifiable conditions.
2. **Transaction value of identical goods:** same goods, same country of origin, same commercial level. Rarely available because "identical" is strict.
3. **Transaction value of similar goods:** commercially interchangeable goods from the same country of origin.
4. **Deductive value:** resale price in the importing country minus profit and general expenses, transport, duties and post-importation processing.
5. **Computed value:** materials, fabrication, profit and general expenses in the country of export. Needs the exporter's cost data.
6. **Fallback:** methods 1 to 5 applied flexibly with reasonable adjustments. Never arbitrary or minimum values, and never the domestic price in the exporting country.

Methods 4 and 5 may be reversed at the importer's request where the regime allows. Freight and insurance follow the importing regime, not the Incoterm: the US generally excludes international freight and insurance from transaction value; the EU generally includes transport and insurance up to the place of entry into the Union. Check the regime each time.

### FTA qualification analysis

1. **Identify applicable agreements and preference schemes** for the origin and destination pair.
2. **Find the product-specific rule** for the HS heading in the agreement's annex: tariff shift, minimum regional value content (RVC), specific process, or a combination.
3. **Trace every non-originating input** through the bill of materials and classify it to test the tariff shift.
4. **Calculate RVC if required.** Where the agreement offers a choice, use the method that gives the better result and verify cost data with the supplier. Formulas: [references/trade-knowledge.md](references/trade-knowledge.md#duty-relief-and-preference).
5. **Apply cumulation** as the agreement permits (bilateral, diagonal or full).
6. **Prepare the certification or statement on origin** in the agreement's required form, and retain the supporting file for the period the agreement sets.

Origin is not the same as free-circulation status: a customs-union movement certificate (for example A.TR between the EU and Türkiye) proves the goods are in free circulation, not that they originate there.

### Screening hit protocol

Screen every party (buyer, seller, consignee, intermediate consignee, end user, forwarder, banks) before shipment and again when a list update lands. When a hit appears, neither auto-block nor auto-clear:

1. **Assess match quality:** name similarity, address correlation, country nexus, aliases, date of birth for individuals. A weak name match (a common starting heuristic is below 85% similarity) with no address or country correlation is likely a false positive: document and clear.
2. **Verify identity:** company registry entries, tax or VAT number, legal entity identifier, website, prior clean transaction history.
3. **Check what the list means.** Example (US): an OFAC SDN match means blocked dealings unless licensed; a BIS Entity List match needs a licence, under the review policy stated for that entry (often presumption of denial); a Denied Persons List match is an absolute prohibition. Look up the equivalent effect for each list you screen against.
4. **Escalate true positives and ambiguous cases** to compliance counsel immediately. Nothing proceeds while a hit is open.
5. **Document:** list and version or date, tool, match details, adjudication rationale, disposition, reviewer. Retain for at least 5 years or the longer local requirement.

**Red flags that require enhanced due diligence:** reluctance to give end-use information; unusual routing (high-value goods through free ports or third countries); willingness to pay cash for expensive items; delivery to a forwarder or trading company with no clear end user; product capability exceeding the stated application; no business background in the product type; order patterns inconsistent with the customer's business.

**Dual-use and military items:** determine the control classification of the item first, then licence requirements by destination, end user and end use. If it is unclear which regime controls an item (for example US EAR versus ITAR), request a formal jurisdiction determination before export; filing under the wrong regime violates both. Details: [references/trade-knowledge.md](references/trade-knowledge.md#export-control).

### Automatic escalation triggers

Adapt roles and money thresholds to the organization; the amounts below are example settings.

| Trigger | Action | Timeline |
|---|---|---|
| Customs detention or seizure | Notify compliance lead and legal counsel | Within 1 hour |
| Restricted party true positive | Halt the transaction, notify compliance officer and legal | Immediately |
| Confirmed sanctions or denied party match | Full stop on all transactions with the entity, globally | Immediately |
| Potential penalty exposure above the set threshold (example: 50,000 in local currency) | Notify head of trade compliance and general counsel | Within 2 hours |
| Customs examination finds a discrepancy | Assign a dedicated specialist, notify the broker | Within 4 hours |
| Trade remedy (AD/CVD) evasion investigation received | Retain outside trade counsel | Within 24 hours |
| Origin verification from a foreign customs authority | Notify affected suppliers, start documentation review | Within 48 hours |
| Decision to file a voluntary or prior disclosure | Legal counsel approval | Before submission |

Escalation chain, tone by counterparty and message templates: [references/communication-and-metrics.md](references/communication-and-metrics.md).

### Voluntary disclosure and penalty mitigation

- Disclosing an error before the authority opens an investigation is the strongest mitigation tool in most regimes. Under US law (19 CFR 162.74) a valid prior disclosure reduces the penalty for negligence or gross negligence to interest on the unpaid duties, and for fraud to one times the lost duties. It requires identifying the violation, giving the correct information and tendering the unpaid duties, and it must come before a formal investigation starts.
- Present mitigating factors systematically, acknowledge real errors, and never concede fraud when the facts support negligence.
- Export control and sanctions regimes have their own voluntary self-disclosure procedures; check each one's effect and filing route.
- Disclosure is filed only with legal counsel approval (escalation table). Penalty tiers and record-keeping periods: [references/trade-knowledge.md](references/trade-knowledge.md#penalties-disclosure-and-record-keeping).

## Verification

- [ ] Every rate, list status, threshold, deadline and rule cited has an official source and access date; anything else is marked `unverified`.
- [ ] The classification record shows the GRI path, headings considered and rejected, the deciding factor and rulings checked; the national line follows from the 6-digit code.
- [ ] The valuation record names the method used and why each earlier method failed; freight and insurance treatment matches the importing regime.
- [ ] Any preference claim cites the product-specific rule, traces every non-originating input, and its RVC arithmetic can be reproduced.
- [ ] Every party in the transaction was screened; every hit has an adjudication record; nothing proceeds with an open hit.
- [ ] The escalation table was walked; triggered items have an owner and a deadline.
- [ ] The output is labelled as analysis and lists what needs broker or counsel sign-off.
- [ ] No party data went to an outside service without recorded user approval.

## Pitfalls

**Classification**
- Multi-function devices: classify by principal function under the notes and GRI 3(b), not by the most expensive component.
- Food preparations versus ingredients (Chapter 21 versus Chapters 7 to 12): check whether the product was prepared beyond simple preservation.
- Textile composites: the weight percentage of fibres decides, not the surface area.
- Parts versus accessories: Section XVI Note 2 decides whether a part goes with the machine or separately.
- Software on physical media: under most tariffs the medium, not the software, drives classification.

**Edge cases where the obvious approach is wrong**
1. **De minimis structuring.** Splitting shipments to stay under a low-value threshold invites aggregation of same-day shipments to one consignee, and low-value entry never removes quota, AD/CVD or other agency requirements. Thresholds are moving: the US suspended duty-free de minimis treatment for most shipments in 2025 and the EU is abolishing its low-value duty exemption. Check the current rule before relying on any threshold.
2. **Transshipment to dodge trade remedies.** Minimal processing in a third country does not confer origin. Substantial transformation needs a new article with a different name, character and use; authorities run evasion investigations with subpoena power.
3. **Dual-use at the military boundary.** Item-based military controls and end-use or end-user based dual-use controls can both claim the same component. Get a jurisdiction determination when ambiguous.
4. **Post-importation price adjustments.** Related-party transfer-pricing true-ups after entry need a reconciliation mechanism when the final price is unknown at entry; without it, the difference becomes duty exposure plus penalties.
5. **First sale valuation.** The US allows the middleman's purchase price (first sale) as customs value under case law if that sale is bona fide, at arm's length and destined for export. The EU and most other regimes value on the last sale before importation.
6. **Retroactive preference claims.** Discovering months later that goods qualified: the US allows post-importation claims within the liquidation period; the EU generally needs valid origin proof under the agreement's conditions and time limits. Timing and documents differ by agreement.
7. **Kits versus components.** A retail kit spanning chapters goes by essential character under GRI 3(b); if no component gives it, GRI 3(c) applies. Sets put up for retail sale follow rules that differ from industrial assortments.
8. **Temporary imports that become permanent.** Equipment under an ATA Carnet or temporary import bond that stays must be discharged by paying full duty plus penalties; after expiry the carnet guarantee is called against the guaranteeing chamber.

**Incoterms**
- FOB and other sea-only terms (FAS, CFR, CIF) are wrong for containerised cargo: risk passes once goods are on board the vessel, long after the shipper loses control at the terminal. Use FCA (or CPT, CIP).
- Incoterms do not transfer title and apply only when the contract incorporates them, with the edition and a precise named place.
- EXW puts export clearance on a foreign buyer who often cannot act as exporter in the seller's country, while the seller may still carry export-control duties.
- DDP: the seller must act as importer of record or use a non-resident importer arrangement, and duties and post-import costs inside the price must be identified so they can be deducted from transaction value.

**Screening**
- Screening only the buyer: forwarders, intermediate consignees, end users and banks are where diversions hide.
- Clearing on name similarity alone without identity checks, or screening once at onboarding and never after list updates.

## Requirements

- No paid service is required. Web access to official sources (national tariff and binding ruling databases, agreement texts, list publishers) is recommended for Hard rule 1.
- Commercial screening platforms and trade content subscriptions are optional. Free official alternatives come first (for example the US Consolidated Screening List, the EU financial sanctions file, the UK sanctions list, the UN Security Council consolidated list), downloaded and searched locally. Sending party data to any outside service needs the user's approval (Hard rule 2).

## References

- [references/trade-knowledge.md](references/trade-knowledge.md): tariff structure and national extensions, documentation requirements, Incoterms 2020, duty relief and preference (RVC formulas, zones, temporary admission, drawback), list catalogue and export control, regional notes (US, EU, UK, China, Türkiye), penalties, disclosure and record-keeping.
- [references/communication-and-metrics.md](references/communication-and-metrics.md): tone by counterparty, message templates, escalation chain, performance indicators.
- [references/record-templates.md](references/record-templates.md): classification, valuation, origin and screening adjudication records.
