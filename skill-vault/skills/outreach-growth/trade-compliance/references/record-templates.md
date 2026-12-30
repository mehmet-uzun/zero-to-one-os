# Record templates

Audit records for the `trade-compliance` skill (Hard rule 5). Keep one record per determination; store with the entry or transaction file for the retention period in `trade-knowledge.md`. Fill every field; write `n/a` with a reason rather than leaving a field blank.

## Classification record

```
Product: {name, internal SKU}
Specification: {materials with %, function, dimensions, intended use; datasheet ref}
Jurisdiction and tariff edition: {e.g. EU CN {year}}; source and access date: {url or publication, date}
Section / Chapter: {numbers}; notes applied: {Section and Chapter notes checked}
Candidate headings: {heading: reason kept or rejected}
GRI path: {GRI 1 | 2(a) | 2(b) | 3(a) | 3(b) | 3(c) | 4 | 5}, then GRI 6
Deciding factor: {e.g. essential character from {component} by {value | bulk | function}}
6-digit subheading: {code}; national line: {code}
Rulings consulted: {database, ruling refs, relevance}
Confidence and open points: {high | medium | low}; {what would change the result}
Prepared by / date; reviewed by / date
Needs broker or counsel sign-off: {yes | no}; why
```

## Valuation record

```
Transaction: {invoice ref, date, currency}
Incoterm and named place: {rule, place}
Importing regime rule for freight and insurance: {included | excluded}; source and access date
Related parties: {yes | no}; if yes, test used to show the price is not influenced
Method used: {1 to 6}; why each earlier method failed: {...}
Price paid or payable: {amount}
Additions: assists {..}, royalties {..}, commissions {..}, packing {..}, proceeds {..}
Deductions: post-import transport {..}, assembly {..}, duties and taxes {..}
Customs value: {amount}; calculation reproducible from: {file ref}
Post-entry adjustment mechanism (if price may change): {reconciliation or correction route}
```

## Origin and preference record

```
Product and HS code: {..}
Agreement or scheme: {name}; product-specific rule: {annex ref, text}; source and access date
Non-originating inputs: {input | HS | value | tariff shift met?}
RVC method and calculation: {formula, figures, result vs threshold}
Cumulation used: {type, partners}
Supplier declarations held: {list, validity dates}
Proof of origin issued: {form, number, date}
Retention until: {date}
```

## Screening adjudication record

```
Party: {name, role in transaction}; transaction ref: {..}
Lists screened and their dates or versions: {..}
Tool and settings: {tool, match threshold}; data shared outside the organization: {none | service, approval ref}
Hit: {listed name, list, entry ref}; match score: {%}
Correlation: address {..}, country {..}, date of birth {..}, aliases {..}, ownership {..}
Identity evidence: {registry entry, tax ID, legal entity identifier, history}
Disposition: {false positive cleared | true positive halted | escalated}
Rationale: {why}
Reviewer and date; escalated to and date (if any)
Retention until: {date}
```

## Escalation log line

```
{date time} | trigger: {from SKILL.md table} | action: {..} | owner: {role} | deadline: {..} | status: {open | closed} | ref: {..}
```
