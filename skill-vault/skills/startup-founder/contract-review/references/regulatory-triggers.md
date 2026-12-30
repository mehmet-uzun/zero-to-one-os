# Regulatory triggers and IP checks

While reviewing, ask: does signing this, or shipping what it enables, pull the company into another regime? If yes, stop and bring the specialist in before signing or building. Designing around a rule early costs a fraction of retrofitting.

## Trigger matrix

| Trigger in the deal or product | Regime (examples) | First step |
|---|---|---|
| Health data (records, claims, patient identifiers) | HIPAA and state breach laws (US), health-data rules elsewhere | Business associate agreement; health specialist counsel |
| Payment card data | PCI DSS (contractual standard) | Scope reduction, tokenisation, certified processor |
| Moving or holding money, crypto custody | Anti-money-laundering rules, money transmitter or payment institution licences | Fintech counsel; licensed partner instead of own licence |
| Lending | Consumer credit, usury and fair lending rules | Bank partnership or licensing analysis |
| Medical claims about software or devices | FDA pathways, EU MDR, ISO 13485 | Regulatory strategy before claims are made |
| Personal data of EU, UK or Turkish residents | GDPR, UK GDPR, KVKK, ePrivacy | DPA, transfer mechanism, DPIA (privacy method) |
| California or other US state residents | CCPA/CPRA and state privacy laws | Notice, opt-out, service-provider terms |
| Children's data | COPPA, GDPR child consent rules | Parental consent, privacy-protective defaults |
| Tokens, crowdfunding, investor offers | Securities law (offering exemptions, investment-contract tests) | Securities counsel, filings |
| Defence, aerospace, dual-use technology, sanctioned destinations | Export control (ITAR, EAR, EU dual-use), sanctions | Classification and screening (trade compliance method) |
| AI system placed on the EU market | EU AI Act risk tiers | Risk classification (AI governance method) |
| AI used in hiring decisions | Local bias-audit and notice laws | Bias audit, candidate notice |
| Telehealth, online prescribing | Medical licensing, controlled substance rules | Jurisdiction-by-jurisdiction licensing plan |
| Insurance sale or underwriting | Insurance regulators | Licensing, agency agreement |

## Wider coverage check

The contract may also touch: terms of service and acceptable use (consumer protection, unfair terms), accessibility obligations for public-facing products, employment law (classification, working time, restraints), corporate structure (authority to sign, intra-group agreements), securities rules (equity-linked payments), export controls and sanctions (end user, destination), and tax (permanent establishment, withholding, stamp duty on signed contracts in some jurisdictions). List each as "triggered / not triggered / unknown"; unknown goes to counsel.

## IP hygiene (before financing, acquisition or a major customer deal)

1. Every founder, employee, contractor, intern and advisor signed an invention assignment before starting work, with a prior-inventions exhibit. Contractors: express present assignment.
2. Open source inventory (`pip-licenses`, `license-checker`, `cargo-license`, `go-licenses`). Permissive (MIT, Apache 2.0, BSD): attribute. Weak copyleft (LGPL, MPL): modifications to the component are shared. Strong copyleft (GPL): distribution can require releasing derivatives. AGPL and similar network licences: apply to SaaS use. For each strong-copyleft item: comply, replace, or document a counsel-approved carve-out.
3. Patents: novel technical inventions are filed before public disclosure (many jurisdictions have no grace period; the US grace period is 12 months); a provisional filing gives 12 months to file the full application and the international route. Business-method and UI-flow ideas are hard to patent.
4. Trade secrets: protected only with reasonable measures (NDAs, need-to-know access, marking, exit procedures, training).
5. Trademarks: clearance search before launch (official registers plus common-law use), register the word mark first, international filing via the Madrid system, police the mark.
6. Copyright: arises automatically; registration matters for enforcement in some jurisdictions.

Patent searches themselves (novelty, freedom to operate) belong to the patent search method.
