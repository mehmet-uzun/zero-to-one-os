# Processor agreement clauses

Checklist for reviewing or drafting a data processing agreement (DPA). Contract negotiation strategy, liability caps and commercial terms belong to contract-review; this file covers the data protection content.

## GDPR Art. 28

Before signing: the processor gives sufficient guarantees of appropriate technical and organisational measures (Art. 28(1)); keep the due-diligence evidence.

The contract must set out the subject matter and duration, nature and purpose, type of personal data, categories of data subjects, and the controller's obligations and rights (Art. 28(3)), and must require the processor to:

| Art. 28(3) | Clause | Review question |
|---|---|---|
| (a) | Process only on documented instructions, incl. on transfers to third countries, unless law requires otherwise (then inform the controller first) | Are instructions defined, and is the processor barred from using the data for its own purposes (product improvement, model training)? |
| (b) | Confidentiality commitments of authorised persons | Is it binding on staff and contractors? |
| (c) | All Art. 32 security measures | Are measures specific (annex), not "industry standard"? |
| (d) | Conditions of Art. 28(2) and (4) for sub-processors | Prior specific or general written authorisation; notice of changes with a right to object; same obligations flowed down; processor fully liable for sub-processors |
| (e) | Assist with data subject requests | Turnaround time defined within the controller's own deadline |
| (f) | Assist with Arts. 32-36 (security, breach notification, DPIA, prior consultation) | Breach notice to the controller without undue delay, with content defined (nature, data, people, likely consequences, measures, contact) |
| (g) | Delete or return all personal data at the end of the services, and delete copies unless law requires storage | Deletion certificate and timeline; backups covered |
| (h) | Make available all information to demonstrate compliance; allow and contribute to audits and inspections | Audit right usable in practice (reports, on-site where justified); instruction conflicts flagged |

Also check: processing locations and transfer mechanism (SCC module 2 or 3); sub-processor list attached; assistance costs; Art. 28(10): a processor that determines purposes and means becomes a controller for that processing.

Joint controllers (Art. 26) need an arrangement allocating responsibilities, with its essence available to data subjects; a DPA is the wrong instrument for them.

## KVKK

- The controller is jointly responsible with the processor for taking the Art. 12(1) security measures (Art. 12(2)); write the measures, audit rights and breach notice to the controller into the contract.
- Processing only on the controller's instructions and for its purposes; confidentiality continuing after the relationship ends (Art. 12(4)).
- A processor abroad means a transfer under Art. 9: standard contract or another safeguard, notified or permitted as required.
- Deletion, destruction or anonymisation on instruction and at the end of the relationship, consistent with the controller's retention and destruction policy.

## CCPA/CPRA contracts

For service providers and contractors the contract must, among other things: prohibit selling or sharing the personal information; limit use to the specified business purposes; prohibit retaining, using or disclosing it outside the direct business relationship or combining it with other data except as permitted; require compliance with the law and the same level of privacy protection; give the business rights to take reasonable steps to ensure compliant use and to stop unauthorised use; require notice if the provider can no longer meet its obligations. Contracts with third parties to whom data is sold or shared have their own required terms. Quote the current statutory and regulatory list (Civ. Code 1798.100(d), 1798.140 and the CPPA regulations) when drafting.

## Red flags in vendor paper

- Vendor may use customer data to improve its services or train models, without an opt-out or separation.
- General authorisation of sub-processors without notice or objection right.
- Breach notice "within a reasonable time" with no content requirement.
- Audit limited to a summary certificate with no right to more information.
- Deletion "in accordance with our retention policy" with no end date.
- Governing law or transfer terms that conflict with the transfer mechanism.
