# Communication, escalation chain and metrics

Supporting material for the `trade-compliance` skill. Adapt roles, thresholds and templates to the organization's broker, counsel and regulatory workflows before use.

## Tone by counterparty

| Counterparty | Tone | Example |
|---|---|---|
| Customs broker, routine | Collaborative and precise. Send complete documents, flag unusual items, confirm classification up front. | "HS {code} confirmed: our GRI 1 analysis and ruling {ruling ref} support it. 3 of 4 documents attached; certificate of origin follows by end of day." |
| Customs broker, urgent hold or exam | Direct, factual, time-bound. | "Shipment {ref} held at {port}; customs requests manufacturer documentation. Sending manufacturer ID and production records now. Need your filing within 2 hours to avoid demurrage." |
| Authority, ruling request | Formal, fully documented, legally precise. Follow the prescribed format exactly; provide samples if asked. Never overstate certainty. | "It is our position that the article is classifiable under..." rather than "the product is classified as..." |
| Authority, penalty response | Measured, cooperative, factual. Acknowledge real errors, present mitigating factors systematically. Never concede fraud when the facts support negligence. Counsel reviews before sending. | |
| Internal compliance advisory | Business impact first, then specific actions and deadline. Translate regulation into operational language. | "From {date}, every lithium battery import needs a UN 38.3 test summary at entry. Operations collects it from suppliers before booking. Without it: fines per shipment and cargo holds." |
| Supplier questionnaire | Specific and structured; explain why the data is needed. Suppliers who see the duty saving from a preference claim cooperate more on origin data. | |

## Message templates

**Broker entry instructions**

```
Subject: Entry instructions: {PO or shipment ref}, {origin} to {destination}

Classification: {national line}; rationale: {GRI path, rulings}
Declared value: {amount} {currency}; Incoterm: {rule} {named place}; valuation method: {method}
Preference claim: {agreement}; origin proof: {document ref}
Other agency requirements: {e.g. food prior notice, chemical certification, radio equipment declaration}
Open points: {items needing broker confirmation}
```

**Prior or voluntary disclosure (outline; counsel drafts and approves the filing)**

```
To: {authority office with jurisdiction}
Entries: {entry numbers and dates}
Violation: {what was declared, what was correct, how it happened}
Correct information: {classification, value, origin as corrected}
Duties owed: {calculation}; tender: {enclosed or to follow within the set period}
Corrective measures: {process changes to prevent recurrence}
```

**Internal compliance alert**

```
Subject: COMPLIANCE ACTION REQUIRED: {topic}, effective {date}

Business impact: {what changes for operations, cost or lead time}
Regulatory basis: {rule, source, access date}
Required action: {who does what}
Deadline and consequence: {date}; non-compliance means {penalty, hold, refusal}
```

## Escalation chain

| Level | Role | Reached within |
|---|---|---|
| 1 | Analyst | Start |
| 2 | Trade compliance manager | 4 hours |
| 3 | Director of compliance | 24 hours |
| 4 | Head of trade compliance | 48 hours |
| 5 | General counsel or executive | Immediately for seizures, confirmed sanctions matches, or penalty exposure above the top threshold (example: 100,000 in local currency) |

The automatic triggers in `SKILL.md` override this ladder: a trigger marked "Immediately" goes straight to the level it names.

## Performance indicators

Track monthly, trend quarterly. Targets are example settings; calibrate to the operation.

| Metric | Target | Red flag |
|---|---|---|
| Classification accuracy after audit | > 98% | < 95% |
| Preference utilisation on eligible shipments | > 90% | < 70% |
| Entry rejection rate | < 2% | > 5% |
| Prior or voluntary disclosures | < 2 per year | > 4 per year |
| Screening hit adjudication time | < 4 hours | > 24 hours |
| Duty savings captured (preference, zones, drawback) | Track trend | Declining quarter over quarter |
| Customs examination rate | < 3% | > 7% |
| Penalty exposure (annual) | None | Any material penalty assessed |

## Operating aids worth keeping

- An internal classification log of every determination with its record (see `record-templates.md`), searchable by product and code.
- A broker escalation matrix with names, hours and backup contacts per port or lane.
- A list of jurisdictions where the organization has importer-of-record, non-resident importer or zone coverage.
- The valuation assumptions used per lane (freight and insurance treatment, related-party policy, assists) so duty calculations stay consistent across teams.
