# Multi-market regulatory strategy (regulated products)

For products that need market authorization in several jurisdictions, mainly medical
devices and IVDs. Pathway choice, classification and submission content are
decisions for the regulatory owner; this reference structures the plan. Every
workflow below ends with an explicit validation gate: do not start the next step
until the gate's evidence exists.

## Workflow: market sequencing

1. Collect intended use, indications, technology, classification hypotheses, target
   markets and dates. **Gate:** product owner and regulatory owner approve the inputs.
2. List applicable regulations and authorities per market. **Gate:** each market has
   a source-ledger entry and an applicability decision owner.
3. Choose a sequence: reference markets first, then markets that accept or lean on
   reference-market evidence or an audit programme, then markets needing local
   testing or clinical data. **Gate:** sequence approved with rationale.
4. Build a master technical file with a localization plan. **Gate:** single-source
   documents identified and their owners named.
5. Execute submissions and track approvals. **Gate:** registration register updated
   per market.

## Market prioritization factors

Score each candidate market with the organization's weights: market size and
strategic value, regulatory complexity, acceptance of existing evidence or audits
(for example MDSAP participation), local testing or clinical requirements, need for
a local representative, language and labeling burden, time to authorization, and
post-market obligations. Record the decision and revisit it when a regulation or
business priority changes.

## Single source versus localization

| Document | Single source | Localization |
|---|---|---|
| Technical file core | Yes | Format and structure per market |
| Risk management file | Yes | Market-specific acceptability language (for example EU AFAP) |
| Clinical data | Yes | Bridging analysis where populations or practice differ |
| QMS certificate | ISO 13485 base | Market-specific audits or inspections |
| Labeling | Master label | Translation, symbols, local requirements |
| Instructions for use | Master content | Translation, local requirements |

## Strategy document template

```
REGULATORY STRATEGY        Product: <name>   Version: <n>   Date: <date>
1. Product overview: intended use; classification hypothesis per market; technology
2. Target markets and timeline: market | pathway | priority | target date
3. Pathway rationale per market (predicates or equivalence, conformity route)
4. Clinical evidence strategy: what each market needs; approach
5. Risks and mitigations: risk | probability | impact | mitigation | owner
6. Resources: internal roles, external support, budget owner
Approval: regulatory owner, product owner, management (record IDs and dates)
```

## Regulatory change impact assessment

```
Change: <description>     Source: <regulation, guidance, standard>
Effective date: <date>    Assessed: <date>    Assessed by: <role>
Affected products: product | impact (H/M/L) | action | owner | due date
Actions: <list with owners and dates>
Approval: regulatory owner and management (record IDs)
```

Monitor official journals and regulator guidance pages, standards-body updates and
notified body communications at a cadence the regulatory owner approves; record
each relevant change in the source ledger before acting on it.
