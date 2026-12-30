# Candidate regimes: what to fetch and in which order

This file deliberately contains no periods, deadlines or authority names. It tells you which provisions to fetch from the official publisher and what each test turns on. Every period and recipient in the output is quoted from the fetched text. Instrument numbers are given for search; confirm each on EUR-Lex (or the national gazette) before citing.

Order inside every regime: temporal applicability on the incident date (and on each duty's own trigger time) -> scope -> trigger test -> duties and recipients -> national layer.

## Contents

- [NIS2](#nis2)
- [GDPR and national personal data regimes](#gdpr-and-national-personal-data-regimes)
- [DORA](#dora)
- [Cyber Resilience Act](#cyber-resilience-act)
- [EU AI Act serious incidents](#eu-ai-act-serious-incidents)
- [Medical devices vigilance](#medical-devices-vigilance)
- [Other candidate regimes](#other-candidate-regimes)
- [How regimes interact](#how-regimes-interact)

## NIS2

Directive (EU) 2022/2555. A directive: duties bind through national transposition, which may be broader than the directive.

| Step | Fetch | Decide |
|---|---|---|
| Scope | Art. 2 (size rules and the regardless-of-size inclusions), Annexes I and II (sectors), Art. 3 (essential vs important) | Is the entity in scope, and in which category |
| Jurisdiction | Art. 26 | Which Member State's regime applies (main establishment rules for some digital providers; multi-state and non-EU cases) |
| Trigger | Art. 23(3) significant incident test; for the provider types listed in Commission Implementing Regulation (EU) 2024/2690 (DNS, TLD, cloud, data centre, CDN, managed and managed security services, online marketplaces, search engines, social networks, trust services), fetch its scope article and the significant-incident provision for that provider type | Is the incident significant |
| Duties | Art. 23(1), (4) staged reports (early warning, notification, intermediate on request, final, progress report for ongoing incidents) and the recipients; Art. 23(1)-(2) communication to service recipients | Which reports, to whom, from which trigger |
| National | The transposition act of the Member State, searched in its language (for example "Meldepflicht" in German law, "meldplicht" in Dutch law) | The concrete CSIRT or competent authority and any stricter national rule; check the act's status and commencement on the incident date |

NIS2 binds entities through EU Member State law; an entity outside the Union is reached only through its EU establishments or the Art. 26 rules (for example a designated representative). Non-EU national cyber laws are separate regimes (see Other candidate regimes).

## GDPR and national personal data regimes

Regulation (EU) 2016/679.

| Step | Fetch | Decide |
|---|---|---|
| Scope | Art. 2, Art. 3 | Material and territorial application |
| Trigger | Art. 4(12) definition of personal data breach | Confidentiality, integrity or availability breach of personal data |
| Controller duty to the authority | Art. 33(1) incl. the risk exception and the clock's trigger, 33(3) content, 33(4) phased information, 33(5) documentation of all breaches | Notify or document the reasoning; from which awareness moment |
| Processor duty | Art. 33(2) | Notify the controller, not the authority |
| Communication to data subjects | Art. 34(1) high-risk threshold, 34(3) exceptions, its own timing standard | Distinct from Art. 33; do not reuse its clock |
| Competent authority | Art. 55, Art. 56 (one-stop shop) with their exceptions; Art. 4(16) main establishment facts | Lead authority or local authority; concrete name only from national designation |

National regimes follow the same steps from their own texts:

- KVKK (Türkiye): Law No. 6698 Art. 12(5) and the Board's decision on breach notification (period, form, notification of data subjects). Sources: mevzuat.gov.tr and kvkk.gov.tr. The privacy-compliance skill keeps the breach register and letter content.
- UK GDPR: Art. 33-34 with the UK regulator; electronic communications providers also under the national electronic communications privacy regulations.
- Other national laws: fetch the national statute and the authority's decision in the language of the law.

## DORA

Regulation (EU) 2022/2554.

| Step | Fetch | Decide |
|---|---|---|
| Scope | Art. 2 (entity categories) and Art. 2(2) exclusions | Is the entity a financial entity; an ICT third-party service provider has no direct Art. 19 duty unless it is itself a financial entity (its escalation to clients is contractual; report it separately) |
| Definitions | Art. 3 | ICT-related incident, major ICT-related incident, significant cyber threat |
| Classification | Art. 18 and the classification RTS (Commission Delegated Regulation (EU) 2024/1772; confirm the number) | Apply the served criteria and thresholds; never improvise "major" |
| Duties | Art. 19 (initial notification, intermediate report, final report; voluntary notification of significant cyber threats; informing clients), the reporting RTS and ITS on content, time limits and templates (Commission Delegated Regulation (EU) 2025/301 and Implementing Regulation (EU) 2025/302; confirm the numbers), Art. 20 | Which reports, content, from which classification moment |
| Recipient | Art. 19 with Art. 46 (competent authority per entity category) and the sectoral cross-reference; national designation | Concrete supervisor only from the designation |
| Relationship with NIS2 | DORA Art. 1(2), NIS2 Art. 4 | Displacement covers corresponding requirements for covered financial entities; NIS2 duties in another capacity remain |

## Cyber Resilience Act

Regulation (EU) 2024/2847. Product-side duties attached to economic-operator roles, not to the incident victim. Full method: [vulnerability-mode.md](vulnerability-mode.md).

| Step | Fetch | Decide |
|---|---|---|
| Temporal gate | Art. 71 (application dates; Art. 14 applies earlier than the main body), Art. 69 (transitional) | Apply at each duty's own trigger moment: awareness after the Art. 14 date is in scope even if exploitation began earlier |
| Scope and capacity | Art. 2, Art. 3 (definitions incl. actively exploited vulnerability and severe incident), Art. 21 (importer or distributor deemed manufacturer), Art. 24 (open-source software stewards) | In which capacity each duty arises |
| Duties | Art. 14 (staged notifications for actively exploited vulnerabilities and for severe incidents, the coordinating CSIRT and ENISA via the single reporting platform, informing users), Art. 19-20 (importer and distributor information duties) | Which reports, recipients, from awareness |

## EU AI Act serious incidents

Regulation (EU) 2024/1689.

| Step | Fetch | Decide |
|---|---|---|
| Temporal gate | Art. 113 and any amending act in force on the incident date | Was Art. 73 applicable to this system on that date |
| Scope | Art. 6 and Annex III (high-risk), Art. 3(49) serious incident | Is the system high-risk; does the event meet the definition |
| Duties | Art. 73(1)-(4) provider reporting and its time limits by incident type; Art. 73(9)-(10) limits where sectoral law already requires equivalent reporting (for example medical devices: only the fundamental-rights limb under the AI Act); Art. 26(5) deployer informs the provider; Art. 55(1)(c) GPAI systemic-risk providers report to the AI Office | Who reports what, to which market surveillance authority |

Classification of the system itself belongs to ai-governance.

## Medical devices vigilance

Regulation (EU) 2017/745 (MDR) and Regulation (EU) 2017/746 (IVDR).

| Step | Fetch | Decide |
|---|---|---|
| Scope | MDR Art. 2 (definitions incl. serious incident, field safety corrective action) | Is the product a device; is the event a serious incident |
| Duties | MDR Art. 87 (reporting of serious incidents and field safety corrective actions, periods by severity), Art. 88 (trend reporting), Art. 89 (analysis), Art. 92 (electronic system); IVDR Art. 82 onward | Report type and period from the text |
| Recipient | MDR Art. 87 and national competent authority designation | Authority of the Member State where the incident occurred |

Medical device coordination group guidance on vigilance is non-binding; it informs interpretation only. Device classification and technical documentation belong to compliance-program.

## Other candidate regimes

Name these as "not evaluated" when the entity's sector or location suggests them, unless the user asks to evaluate one:

- Electronic communications providers: personal data breach rules under the ePrivacy Directive Art. 4 and Commission Regulation (EU) No 611/2013; national telecom security rules.
- Trust service providers: eIDAS breach and security incident rules as amended.
- Energy, transport, health or banking sector rules layered on NIS2 or DORA.
- Türkiye: the cybersecurity law adopted in 2025 and the information and communication security measures for critical sectors; sector regulators (for example the telecom regulator). Fetch from resmigazete.gov.tr or mevzuat.gov.tr, confirm the law number and its incident provisions before stating any duty.
- United States: securities disclosure of material cybersecurity incidents, state breach notification laws, health data breach rules, federal critical-infrastructure reporting rules. Same method, official sources only.

## How regimes interact

- Roles are independent per regime: one entity can be an essential entity under NIS2, a controller under the GDPR and a manufacturer under the CRA for the same event.
- Clocks never transfer between regimes or entities: each has its own trigger (awareness, classification as major, determination of significance) and its own timestamp.
- Displacement must come from served text (DORA Art. 1(2) with NIS2 Art. 4; AI Act Art. 73(9)-(10)); never assume cumulation or displacement.
