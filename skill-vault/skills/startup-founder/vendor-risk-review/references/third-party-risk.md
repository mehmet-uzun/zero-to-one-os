# Third-party risk

## Two different clocks

| Clock | Driven by | Cadence |
|---|---|---|
| Performance review (scorecard, SLA) | Criticality tier | tier-1 quarterly, tier-2 semi-annual, tier-3 at renewal |
| Security assessment depth | Risk class from the classifier | see table below |

### Assessment by risk class

| Class | Typical data access | Frequency | Evidence |
|---|---|---|---|
| Critical | Processes or stores your customers' data, or holds privileged access | Annual full assessment plus continuous monitoring | SOC 2 Type II (or ISO 27001 certificate with statement of applicability) issued within 12 months, penetration test summary, full questionnaire, security review call |
| High | Accesses your environment | Annual | SOC 2 Type II or equivalent plus questionnaire |
| Medium | Indirect access, support tools | Annual questionnaire | Current certifications plus standard questionnaire |
| Low | No data or system access | Every two years | Basic questionnaire |

A standardised questionnaire (a SIG-style full or lite set) is the floor for tier-2 and tier-3; tier-1 and Critical vendors get the full set plus report review. The supplier-relationship controls in ISO/IEC 27036 and the supply chain practices in NIST SP 800-161 are good checklists for what to ask.

## Reading a SOC 2 report

- Type II covers operating effectiveness over a period (usually 6-12 months); Type I is a point in time. Prefer Type II for anything High or above.
- Check the period end date and get a bridge letter for the gap to today.
- Read the exceptions and the auditor's opinion (qualified opinions matter), not just the cover.
- Check the scope: are the systems you use in it?
- **Sub-service organisations.** Under the *carve-out* method, the report excludes the controls of the vendor's own providers (hosting, for example) and refers to their reports; under the *inclusive* method they are covered. Carve-out is common: get the sub-service reports for anything critical.
- **Complementary user entity controls (CUECs).** The report lists controls the customer must operate for the vendor's controls to work (for example your own access reviews of the vendor tool). Map each one to an owner on your side; an unmapped CUEC is a gap in your controls, not the vendor's.
- A questionnaire answer is self-attestation; a report is evidence. Verify certificate validity dates.

## Risk patterns behind real third-party incidents

These patterns recur in public post-mortems of supply chain and vendor breaches:

1. **Trusted update channel compromised.** A widely deployed product's build or update pipeline is backdoored; every customer installs the malicious update. Ask about build integrity, signing and the vendor's own suppliers.
2. **Low-tier vendor, high-tier access.** A maintenance or facilities contractor's credentials give a path into core networks. Access privilege, not business importance, sets the risk; segment vendor access.
3. **Market-wide single point of failure.** A vendor used by most of a market is a shared outage or attack path; plan the break-glass for losing it entirely for two weeks.
4. **Shared-responsibility misunderstanding.** A cloud customer assumes the provider catches misconfiguration that the contract makes the customer's job. Ask "what is my responsibility under your model?", not only "are you certified?".
5. **Vendor super-admin reach.** Vendor staff tooling crosses tenant boundaries without strong authentication or customer-visible logs. Ask who at the vendor can access your tenant, how that is authenticated and how you can audit it.
6. **Subcontractor of a subcontractor.** An outsourced support engineer with remote tools is compromised; customers did not know the subcontractor existed, and disclosure came late. Require fourth-party disclosure and incident notice within 24-72 hours of awareness.
7. **Open source inside vendor products.** A vulnerable transitive component sits in many vendor products; without component lists, finding exposure takes weeks. Require an SBOM or equivalent from tier-1 and tier-2 vendors.

## Fourth parties

For tier-1 vendors ask: the top 5 subcontractors, which ones touch your data, where they are, and how changes are notified. Flow-down of security and confidentiality obligations should be in the contract.

## AI inside vendor services

Vendors increasingly embed AI features into existing services. For each vendor with AI features, ask:

- Is our data, input or output used to train or improve any model (theirs or a provider's)? Can we opt out, contractually?
- Which AI sub-processors or model providers receive our data, and where?
- Will we be notified before model or provider changes that affect outputs or data flows?
- Who is responsible for monitoring output quality and drift, and for incidents?
- On exit, are prompts, outputs, fine-tuned models or embeddings derived from our data deleted?

Record answers in the `ai` field. These features belong in your AI system inventory; the ISO/IEC 42001 third-party and customer relationships controls (Annex A.10 group) and the AI governance method cover the management-system side.

## Regulatory blast radius

Note which regimes a vendor's failure would touch (health data, card data, personal data, financial reporting controls). The `--profile` flag raises the weight of security for regulated sectors; deep privacy questions (DPA content, transfers) go to the privacy method, and incident notification duties to the incident-reporting method.
