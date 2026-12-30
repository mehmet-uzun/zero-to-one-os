# DPIA method and multi-regime mapping

`scripts/dpia_generator.py` produces the screening result, the risk matrix and a report draft; this file is the method behind it.

## Screening

1. Is the processing on the supervisory authority's published list of operations requiring a DPIA (GDPR Art. 35(4))? Yes: required.
2. Does an Art. 35(3) case apply? (a) systematic and extensive evaluation incl. profiling with legal or similarly significant effects; (b) large-scale special-category or criminal-offence data; (c) systematic large-scale monitoring of a publicly accessible area. Yes: required.
3. Count the nine EDPB-endorsed criteria (WP248 rev.01): evaluation or scoring; automated decisions with legal or similar effect; systematic monitoring; sensitive or highly personal data; large scale; matching or combining datasets; vulnerable data subjects; innovative technology; processing that prevents exercising a right or using a service. Two or more: required in most cases. One: consider and record the reasoning.
4. Not required: record the screening and its reasoning; re-screen on change. The authority's list of exempt operations (Art. 35(5)), if published, can also settle it.

"Large scale" factors: number of people (absolute or as a share of the population), volume and range of data, duration, geographic extent.

## Process

| Phase | Work | Output |
|---|---|---|
| Prepare | Screening, team (owner, security, legal, DPO), data flow diagrams | Screening record |
| Describe (Art. 35(7)(a)) | Nature, scope, context, purposes; data sources, collection, storage, recipients, retention | Systematic description |
| Necessity and proportionality (Art. 35(7)(b)) | Less intrusive alternatives, minimisation, retention justification, principles check | Assessment text |
| Risks (Art. 35(7)(c)) | Risks to rights and freedoms by category, likelihood x impact | Risk matrix |
| Measures (Art. 35(7)(d)) | Technical, organisational, contractual measures; residual risk | Measure plan with owners |
| Consult | DPO advice (Art. 35(2)); views of subjects where appropriate (Art. 35(9)); prior consultation if high residual risk remains (Art. 36) | Records |
| Sign off and review | Owner, DPO, controller; review on change, incident, complaint, legal change, at least yearly | Signed DPIA |

Art. 36: when measures cannot bring the risk down, consult the supervisory authority before processing; the authority answers within the period in Art. 36(2), which it can extend. Quote the period from the text if timing matters.

## Risk matrix

Score = likelihood (1-5) x impact (1-5): 1-4 minimal, 5-9 low, 10-14 medium, 15-19 high, 20-25 critical. Impact is about the people, not the organization.

| ID | Category | Raised when | Typical measures |
|---|---|---|---|
| PR-01 | Data minimisation | Many data elements without justification | Element-by-element justification; drop the rest |
| PR-02 | Purpose limitation | Secondary purposes | Compatibility test or new basis; purpose tags |
| PR-03 | International transfer | Third-country flows without documented mechanism | Mechanism plus impact assessment and supplementary measures |
| PR-04 | Automated decisions | No human review | Human review, explanation, contest route, bias testing |
| PR-05 | Data subject rights | No tested request process | End-to-end workflow across systems and processors |
| PR-06 | Processors | No processing agreement | Art. 28(3) agreement, sub-processor control, audits |
| PR-07 | Security | Missing encryption or access control | Encryption, least privilege, logging, breach detection |
| PR-08 | Retention | No defined periods | Schedule plus automated deletion or anonymisation |
| PR-09 | Consent and transparency | Consent without records, notice missing | Granular logged consent, layered notice |
| PR-10 | Special categories and vulnerable people | Art. 9 data, children, patients, employees | Art. 9(2) condition, extra controls, age or guardian checks |

Harms to consider for each: loss of control, discrimination, identity theft or fraud, financial loss, reputational damage, loss of confidentiality of professional secrets, re-identification, physical harm, psychological harm, chilling effects, denial of service or rights.

Residual risk: re-score after measures. Low or medium: accept with a documented decision. High: more measures or DPO escalation. High that cannot be reduced: prior consultation.

## One activity, several regimes

| Regime or framework | What it asks for this activity |
|---|---|
| EU GDPR | Art. 35 DPIA when screened in; Art. 36 prior consultation for unmitigated high risk |
| UK GDPR | Art. 35 DPIA; the regulator's high-risk list; Art. 36 |
| KVKK | No statutory DPIA; record the risk analysis behind the Art. 12 technical and administrative measures, following the Authority's personal data security guide; special categories need the Board's adequate-measures decision applied |
| CCPA/CPRA | Risk assessment or cybersecurity audit duties under the current CPPA regulations for listed processing; quote applicability and dates from the regulation |
| EU AI Act | Deployer FRIA (Art. 27) where it applies complements the DPIA; the provider's Art. 13 information feeds the DPIA (Art. 26(9)); run ai-governance |
| Voluntary privacy framework | Map the activity to Identify-P, Govern-P, Control-P, Communicate-P, Protect-P outcomes for a programme view |

Write one DPIA document with a section per regime rather than separate documents that drift apart.

## Content checklist

- [ ] Screening recorded with criteria and decision
- [ ] Nature, scope, context and purposes described; data flows mapped; recipients and retention stated
- [ ] Lawful basis per purpose; special-category condition; balancing test where relevant
- [ ] Necessity and proportionality reasoned, alternatives named
- [ ] Every risk category considered; likelihood and impact justified
- [ ] Measures with owners and dates; residual risk scored
- [ ] DPO advice recorded; subjects' views sought or reason recorded
- [ ] Prior consultation decision recorded
- [ ] Signed off; review date and triggers set
- [ ] After sign-off: notice, register and contracts updated; measures tracked to completion
