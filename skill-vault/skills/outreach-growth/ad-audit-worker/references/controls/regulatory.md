# Slice: regulatory and privacy (cross-platform)

Domain `regulatory-compliance`. Categories: `privacy_consent`, `disclosure`, `data_processing`, `consumer_protection`, `ai_advertising`, `mutation_governance`. Findings feed regulatory exposure (P0 critical, P1 high), reported separately from health.
Not legal advice: record observations and route to qualified counsel. Establish the operator's markets first; return `not_applicable` for regimes that do not apply. Mutable obligations need a dated regulator or platform source (registry ids `consent-signal-requirements`, `ai-ad-disclosure-rules`).

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| REG-01 | privacy_consent | critical | Lawful basis and consent for tracking and personalization | consent obtained and respected before tracking or personalized ads where required; withdrawal honored | consent tool config, tag order |
| REG-02 | data_processing | high | Processing agreements and transfers | agreements with platforms and vendors in place; cross-border transfer mechanism recorded | contracts list |
| REG-03 | data_processing | high | Data minimization and retention | only needed fields sent; hashing not used to justify extra collection; retention and deletion rules defined for exports and audience lists | data map |
| REG-04 | data_processing | critical | Customer-list audiences | lists uploaded only with permission, minimized, hashed per platform rule, deleted on schedule | audience upload record |
| REG-05 | disclosure | high | Advertising disclosure | sponsored, partnership and endorsement disclosures present where required | creative sample |
| REG-06 | consumer_protection | high | Claims, pricing and offers lawful | price, discount, "free", testimonial and comparative claims substantiated; terms visible | claim list, page capture |
| REG-07 | ai_advertising | medium | AI-generated or synthetic creative disclosure | disclosure applied where the market or platform requires it | creative inventory |
| REG-08 | mutation_governance | high | Account mutation governance | writes require named approval, ceilings, audit record, rollback; no unattended automation without limits | governance doc, mutation guard config |
| REG-09 | privacy_consent | high | Special-category and children's data | no use of sensitive or minors' data for targeting or measurement where prohibited | targeting and event schema |
