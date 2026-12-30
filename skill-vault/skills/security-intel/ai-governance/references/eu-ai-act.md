# EU AI Act article map (Regulation (EU) 2024/1689)

Working map for classification, roles and obligations. It paraphrases the text as adopted; quote the official text (EUR-Lex, consolidated version) for every decision, and take dates only from `ai-act-ledger.json` after verifying them.

## Contents

- [Is it an AI system at all](#is-it-an-ai-system-at-all)
- [Classification order](#classification-order)
- [Prohibited practices (Art. 5)](#prohibited-practices-art-5)
- [High-risk: Annex III and the Art. 6(3) derogation](#high-risk-annex-iii-and-the-art-63-derogation)
- [Roles and the value chain](#roles-and-the-value-chain)
- [Conformity assessment routes (Art. 43)](#conformity-assessment-routes-art-43)
- [Transparency (Art. 50)](#transparency-art-50)
- [General-purpose AI models (Art. 51-56)](#general-purpose-ai-models-art-51-56)
- [Deployer duties, FRIA and explanation](#deployer-duties-fria-and-explanation)
- [Post-market monitoring and serious incidents](#post-market-monitoring-and-serious-incidents)
- [Penalties](#penalties)
- [Interaction with the GDPR](#interaction-with-the-gdpr)
- [Route to legal review](#route-to-legal-review)

## Is it an AI system at all

Art. 3(1): a machine-based system designed to operate with varying levels of autonomy, that may exhibit adaptiveness after deployment, and that infers from its input how to generate outputs such as predictions, content, recommendations or decisions. Commission guidelines on the definition exclude simple rule-based systems that only execute human-defined rules. Record the reasoning when you decide a system is out of scope.

## Classification order

`scripts/ai_system_risk_classifier.py` applies this order and reports the citation that produced the tier:

1. Art. 5 prohibited practice in its prohibited context: stop.
2. Art. 6(1): the system is a safety component of, or itself is, a product under the Union harmonisation law in Annex I, and that product needs third-party conformity assessment.
3. Art. 6(2): the use case is listed in Annex III.
4. Art. 6(3): an Annex III system is not high-risk when one of four conditions applies and it poses no significant risk of harm; it is always high-risk when it profiles natural persons (second subparagraph).
5. Art. 50 transparency trigger (applies on top of any non-prohibited tier).
6. Otherwise minimal risk: only Art. 4 AI literacy and voluntary codes (Art. 95).

## Prohibited practices (Art. 5)

| Point | Practice | Context that matters |
|---|---|---|
| 5(1)(a) | Subliminal, manipulative or deceptive techniques | Material distortion of behaviour and significant harm |
| 5(1)(b) | Exploiting vulnerabilities | Age, disability, specific social or economic situation |
| 5(1)(c) | Social scoring | Detrimental treatment in unrelated contexts or disproportionate to the behaviour; not limited to public bodies |
| 5(1)(d) | Predicting criminal offences | Based solely on profiling or personality traits |
| 5(1)(e) | Untargeted scraping of facial images | From the internet or CCTV to build recognition databases |
| 5(1)(f) | Emotion recognition | Only in the workplace and education institutions; medical or safety reasons excepted. Elsewhere it is Annex III point 1 and Art. 50(3) |
| 5(1)(g) | Biometric categorisation | Inferring race, political opinions, trade union membership, religious or philosophical beliefs, sex life or sexual orientation |
| 5(1)(h) | Real-time remote biometric identification | Publicly accessible spaces, law enforcement, narrow objectives in Art. 5(1)(h) and safeguards in Art. 5(2)-(7) |

The list can change through amendment; check the consolidated text and the Commission guidelines on prohibited practices.

## High-risk: Annex III and the Art. 6(3) derogation

| Annex III point | Area | Derogation in practice |
|---|---|---|
| 1 | Biometrics: remote identification (not mere verification), categorisation by sensitive or protected attributes, emotion recognition | Rare; also check Art. 5 first |
| 2 | Safety components in critical digital infrastructure, road traffic, water, gas, heating, electricity | Rare: safety components affect operation by definition |
| 3 | Education: access and admission, evaluating learning outcomes, assessing education level, monitoring behaviour in tests | Narrow procedural tasks only (for example form OCR) |
| 4 | Employment: recruitment and selection, decisions on terms, promotion, termination, task allocation by behaviour or traits, monitoring and evaluating performance | Profiling is almost always present, so the derogation fails |
| 5 | Essential services: public benefits eligibility, creditworthiness and credit scores (fraud detection excepted), life and health insurance risk and pricing, emergency call triage | Profiling usually present |
| 6 | Law enforcement uses listed in the annex | Rare |
| 7 | Migration, asylum and border control uses listed in the annex | Rare |
| 8 | Administration of justice; influencing elections or voting behaviour (logistics tools excepted) | Rare |

Art. 6(3) conditions: (a) narrow procedural task; (b) improves the result of a previously completed human activity; (c) detects decision patterns or deviations without replacing or influencing the human assessment without proper review; (d) preparatory task to an Annex III assessment.

When a provider relies on Art. 6(3): document the assessment before placing on the market and hand it to authorities on request (Art. 6(4)), and register the system (Art. 49(2)). A wrong derogation claim is itself a compliance failure.

## Roles and the value chain

| Role | Definition | Core articles |
|---|---|---|
| Provider | Develops or has developed an AI system or GPAI model and places it on the market or puts it into service under its own name or trademark (Art. 3(3)) | Art. 8-21, 43, 47-49, 72-73 |
| Deployer | Uses an AI system under its authority, except personal non-professional use (Art. 3(4)) | Art. 26, 27, 50(3)-(4), 86 |
| Authorised representative | EU person mandated in writing by a non-EU provider (Art. 3(5)) | Art. 22, 54 |
| Importer | EU person placing on the market a system bearing a third-country provider's name (Art. 3(6)) | Art. 23 |
| Distributor | Other supply-chain actor making a system available (Art. 3(7)) | Art. 24 |

Art. 25(1): a distributor, importer, deployer or other third party becomes the provider of a high-risk system when it puts its name or trademark on it, makes a substantial modification that keeps it high-risk, or changes the intended purpose of a non-high-risk system (including a general-purpose AI system) so that it becomes high-risk. One organization often holds several roles at once; run the obligation tracker per role.

## Conformity assessment routes (Art. 43)

`scripts/conformity_assessment_planner.py` encodes these rules:

| Case | Route |
|---|---|
| Annex I product (Art. 6(1)) | The sectoral procedure, with Chapter III Section 2 requirements assessed inside it (Art. 43(3)) |
| Annex III point 1, harmonised standards or common specifications applied in full | Provider chooses internal control (Annex VI) or notified body (Annex VII) (Art. 43(1)) |
| Annex III point 1, standards not applied, applied in part, or not available | Annex VII with a notified body (Art. 43(1)) |
| Annex III points 2-8 | Internal control (Annex VI), no notified body (Art. 43(2)) |
| Substantial modification | New conformity assessment (Art. 43(4)) |

Afterwards: EU declaration of conformity (Art. 47, Annex V), CE marking (Art. 48), registration (Art. 49, Annex VIII). Annex IV has nine documentation points; the planner prints them as a checklist.

## Transparency (Art. 50)

| Paragraph | Who | Duty |
|---|---|---|
| 50(1) | Provider | People are informed they interact with an AI system, unless obvious |
| 50(2) | Provider | Synthetic audio, image, video or text output marked in a machine-readable, detectable way |
| 50(3) | Deployer | Inform people exposed to emotion recognition or biometric categorisation |
| 50(4) | Deployer | Disclose deep fakes; disclose AI-generated text published to inform the public on matters of public interest (editorial-responsibility exception) |

These duties stack with high-risk obligations.

## General-purpose AI models (Art. 51-56)

- Definition: Art. 3(63). The model track is separate from the system tiers; a downstream system built on a model is classified on its own.
- Systemic risk: high-impact capabilities, presumed when cumulative training compute is greater than 10^25 FLOPs (Art. 51(2)), or designated by the Commission under Annex XIII criteria (Art. 51(1)(b), Art. 52).
- Art. 52(1): notify the Commission when the threshold is met or known to be met; the provider may argue against the presumption.
- Art. 53(1) for every GPAI provider: (a) technical documentation (Annex XI); (b) information for downstream providers (Annex XII); (c) copyright policy incl. text-and-data-mining reservations; (d) public summary of training content.
- Art. 53(2): free and open-source models without systemic risk are exempt from (a) and (b), not from (c) and (d).
- Art. 54: non-EU providers appoint an authorised representative.
- Art. 55: systemic-risk models add evaluation incl. adversarial testing, systemic risk assessment and mitigation, serious incident reporting to the AI Office, and cybersecurity.
- Art. 56: codes of practice can be relied on to show compliance until harmonised standards exist.
- Fine-tuning or modifying a model can make the modifier a provider for the modification; this boundary is a legal-review item.

## Deployer duties, FRIA and explanation

- Art. 26: use per instructions, competent human oversight, input data quality where controlled, monitoring and suspension, log retention, informing workers before workplace use, public-authority registration, informing affected persons, cooperation.
- Art. 27 FRIA before first use, for deployers that are bodies governed by public law or private entities providing public services, and for deployers of Annex III point 5(b) (creditworthiness) and 5(c) (life and health insurance) systems. Contents: processes, period and frequency of use, affected categories of persons, specific risks of harm, human oversight measures, measures if risks materialise. Notify the market surveillance authority of the results. A DPIA can be complemented, not replaced.
- Art. 86: right to an explanation of the role of the AI system in an individual decision with legal or similarly significant effects.

## Post-market monitoring and serious incidents

- Art. 72: providers run a post-market monitoring system proportionate to the risk, based on a monitoring plan that is part of Annex IV.
- Art. 73: providers report serious incidents (Art. 3(49)) to the market surveillance authority of the Member State where it occurred, within the time limits in Art. 73(2)-(4); the limit depends on the incident type. Use the incident-reporting-obligations method to quote the limits from the fetched text and run the clock.

## Penalties

Art. 99: up to EUR 35 million or 7% of worldwide annual turnover for Art. 5 breaches; up to EUR 15 million or 3% for most other operator obligations; up to EUR 7.5 million or 1% for incorrect or misleading information to authorities; for SMEs the lower amount applies. Art. 101: fines for GPAI providers. Check the consolidated text before quoting amounts.

## Interaction with the GDPR

- The AI Act does not replace the GDPR. Personal data in training, testing or operation needs a lawful basis and, for high-risk processing, a DPIA (use privacy-compliance).
- Art. 10(5): special categories may be processed strictly for bias detection and correction, under listed safeguards, and deleted once the bias is corrected.
- Art. 26(9): deployers use the provider's Art. 13 information for their DPIA.
- Art. 86 adds to, and does not replace, GDPR Art. 22 safeguards for automated decisions.

## Route to legal review

Flag, do not decide: whether something is an AI system; Art. 5 boundary cases and exceptions; Art. 6(3) derogations; substantial modification and change of intended purpose (Art. 25); GPAI status, compute estimates and designation; the open-source exemption; which date applies after any amendment. The output template in `denetim-sorulari.md` keeps these in a separate "Legal review required" section.
