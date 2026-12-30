# Cross-border transfers and transfer impact assessments

A transfer happens whenever personal data is made accessible to a recipient in another country: hosting, support access from abroad, processor sub-processing, group sharing. Map every flow first (register field `transfers`), then decide the mechanism per destination and recipient.

## GDPR Chapter V decision path

1. Adequacy (Art. 45): the destination, territory or sector has a Commission adequacy decision. Check the Commission's current list; for the United States, the recipient must be certified under the EU-US Data Privacy Framework and the certification must cover the data type.
2. Appropriate safeguards (Art. 46) with enforceable rights and effective remedies:
   - Standard contractual clauses (Commission Implementing Decision (EU) 2021/914): module 1 controller to controller, 2 controller to processor, 3 processor to processor, 4 processor to controller. Complete Annex I (parties, data, purposes), Annex II (technical and organisational measures specific to the transfer) and Annex III (sub-processors). The pre-2021 clauses are no longer valid.
   - Binding corporate rules (Art. 47), approved codes of conduct or certifications with binding commitments.
3. Derogations (Art. 49) only for occasional, non-repetitive transfers: explicit consent after being informed of the risks, contract necessity, important public interest, legal claims, vital interests, public register. Document the reliance (Art. 49(6)).

## Transfer impact assessment (EDPB Recommendations 01/2020)

| Step | Work |
|---|---|
| 1 Know your transfers | Data, purpose, recipients, onward transfers, storage and access location |
| 2 Identify the tool | Adequacy, SCCs, BCRs, derogation |
| 3 Assess the destination law and practice | Public-authority access powers, oversight, redress, how they apply to this recipient and data type (CJEU C-311/18 set the standard) |
| 4 Supplementary measures | Technical (encryption with keys held only in the exporting jurisdiction, pseudonymisation where the mapping stays at home, split processing), contractual (transparency on access requests, challenge obligations), organisational (data minimisation, access policies) |
| 5 Procedural steps | Adapt clauses, notify where required |
| 6 Re-evaluate | At intervals and when the law, the recipient or the data changes |

Record the conclusion: transfer may proceed, proceed with listed measures, or stop. Data in clear text that the recipient must process cannot be protected by encryption alone; say so rather than overstating the measure.

## UK GDPR

- UK adequacy regulations ("data bridges"), including the UK extension to the Data Privacy Framework for certified US recipients.
- International Data Transfer Agreement (IDTA) or the UK Addendum to the EU SCCs, with a transfer risk assessment.
- The Data (Use and Access) Act 2025 reframes the test for transfers; check which provisions have commenced before relying on them.

## KVKK (Law 6698 Art. 9, regime in force since 1 June 2024)

1. A processing condition under Art. 5 or Art. 6, and an adequacy decision by the Board for the country, sector or international organization.
2. Without adequacy, provided the data subject can exercise rights and has effective remedies in the destination, one of the appropriate safeguards:
   - an agreement between public institutions or international organizations, with Board permission;
   - binding corporate rules approved by the Board;
   - the standard contract announced by the Board, notified to the Authority after signature within the period in Art. 9 (read it from the text; failure to notify is fined);
   - a written undertaking with Board permission.
3. Without adequacy or safeguards, incidental (non-repetitive) transfers only on the grounds listed in Art. 9 (for example explicit consent after information on the risks, contract necessity, legal claims, vital interests).
4. Onward transfers from the recipient are subject to the same rules. The implementing regulation on transfers abroad and the Board's standard contract texts set the details; use the texts published on the Authority's website.

## CCPA/CPRA

No transfer restriction by destination. Contracts with service providers, contractors and third parties must contain the terms the statute and regulations require (purpose limits, no selling or sharing, compliance and notification duties). See [dpa-clauses.md](dpa-clauses.md#ccpacpra-contracts).

## Red flags

- Remote support or administrator access from a third country not listed as a transfer.
- A US recipient assumed to be covered without checking its certification and scope.
- SCC Annex II copied from a template without measures specific to the transfer.
- Transfers relying on Art. 49 consent for routine, repetitive flows.
- KVKK standard contracts signed but never notified to the Authority.
- Sub-processor chains abroad without flow-down terms.
