# Fairness testing and agent-specific ethical risks

## Contents

- [Verify before citing](#verify-before-citing)
- [Intake questions](#intake-questions)
- [Bias assessment protocol](#bias-assessment-protocol)
- [Choosing fairness metrics](#choosing-fairness-metrics)
- [Four-fifths rule with a significance test](#four-fifths-rule-with-a-significance-test)
- [Generative and agentic systems](#generative-and-agentic-systems)
- [Explainability limits for LLM systems](#explainability-limits-for-llm-systems)

## Verify before citing

Regulatory dates, standard versions and risk-list rankings change within months. Before a deliverable cites any of them, run a web search, fetch the publisher's own page (EUR-Lex, the standards body, the list owner) and cite that page with its access date. If the fetch fails, write "not verified" next to the claim instead of using memory.

## Intake questions

Ask for what is missing before choosing a method:

1. System type: classical ML, LLM or generative, or agentic (tool-using).
2. Jurisdictions of deployment and of the affected people.
3. Protected characteristics and vulnerable groups plausibly affected; which attributes are available for testing and under what lawful basis.
4. Decision authority: advisory (a human decides) or binding (the output is final).
5. Existing documentation: model card, data lineage, prior audits, incident history.

## Bias assessment protocol

1. Data audit: representation of each group in training, validation and test data; label quality per group; historical bias in the target variable; proxies for protected attributes (postcode, name, school, gaps in employment).
2. Model behaviour: metrics per group and per intersection (for example age band x sex); edge cases; adversarial probing with counterfactual inputs that change only the protected attribute or its proxy.
3. Outcome monitoring: disparities in production decisions, complaints and appeals per group, long-run effects (feedback loops), drift per group.
4. Record the choice of metrics, thresholds and reference group, with reasons, before seeing the results.

Dimensions to consider: demographic, socioeconomic, cultural and language, temporal (historical patterns), confirmation (feedback loops that reinforce earlier decisions).

## Choosing fairness metrics

| Metric | Equal across groups | Use when | Caveat |
|---|---|---|---|
| Demographic parity | Selection rate | Access decisions where base rates should not drive outcomes | Ignores true qualification; can conflict with accuracy |
| Equal opportunity | True positive rate | Missing a qualified person is the main harm (hiring, credit approval) | Needs reliable ground truth |
| Equalized odds | True and false positive rates | Both wrong approvals and wrong denials harm | Usually incompatible with calibration when base rates differ |
| Calibration | Observed rate at each predicted score | Scores are read as probabilities by humans | Can hold while error rates differ widely |
| Individual fairness | Similar people, similar outcomes | A defensible similarity measure exists | Hard to define the measure |
| Procedural fairness | Explanation, appeal, consistent rules | Always, for decisions about people | Process evidence, not a number |

When base rates differ, calibration and equalized odds cannot both hold; choose by the harm the decision causes and write the reason down.

`scripts/fairness_metrics.py` computes selection rate, TPR, FPR, PPV and calibration error per group, plus demographic parity, equal opportunity and equalized odds differences. Optional open-source packages for deeper work (mitigation algorithms, dashboards): `fairlearn`, `aif360`, `aequitas`.

## Four-fifths rule with a significance test

1. Impact ratio = selection rate of a group / selection rate of the reference group (default: the highest-rate group).
2. A ratio below 0.8 is only a candidate. Test the difference: Fisher exact test when any expected cell count is below 5, otherwise a two-proportion z-test.
3. Report an adverse impact signal only when the ratio is below 0.8 and the test is significant at the chosen alpha. Report "below 0.8, not significant" and "significant, ratio above 0.8" separately; both still deserve a note.
4. Groups smaller than the minimum size (default 30) are inconclusive; collect more data or widen the window instead of concluding.
5. With many groups, control for multiple comparisons (for example divide alpha by the number of comparisons) and say so.
6. A signal is a reason to investigate data, features and thresholds. It is not a legal finding of discrimination; legal conclusions go to counsel.

## Generative and agentic systems

Risk sources to add to the register for LLM and generative systems (from the generative-AI profile of a public AI risk framework; verify the current list): CBRN information uplift, confabulation, dangerous or hateful content, data privacy, environmental impact, harmful bias and homogenization, human-AI configuration, information integrity, information security, intellectual property, obscene or abusive content, value chain and component integration.

Agent-specific risks (public risk lists for LLM applications and for agentic applications cover these; verify item names and numbering on the list owner's site before citing):

| Risk | What to check | Control |
|---|---|---|
| Goal hijack and prompt injection | Can tool output, retrieved text or another agent change the objective | Treat all external content as untrusted data; validate at tool boundaries |
| Objective drift | Does a long multi-turn context shift the effective goal | Re-anchor on the task; limit context carry-over |
| Excessive privilege | Credentials, file system, network and tool scope beyond the task | Least privilege per task; scoped, short-lived credentials |
| Irreversible actions | Deletion, payments, external sends, production changes | Human approval gate with enough context to decide, not a rubber stamp |
| Inter-agent trust | Unverified identity and authority of called agents | Treat sub-agent output like user input; document the trust hierarchy |
| Memory and context poisoning | What enters long-term memory or the vector store, from which sources | Provenance and validation before persistence; periodic memory audit |
| Tool blast radius | Harm if a tool is called with malicious or wrong parameters | Rank tools by blast radius; confirmations, rate limits, audit logs; remove unused tools |
| Cascading failures and rogue behaviour | Errors propagating across agents; actions outside the authorized scope | Automatic escalation to a human checkpoint; kill switch |
| Supply chain | Third-party models, datasets, plugins, fine-tunes | Inventory with versions and sources; review before adoption |

Implementation of these defenses belongs to the llm-app-security method; this skill records them as risks and controls (Annex A mapping: A.6.2.4, A.6.2.6, A.6.2.8, A.9.2, A.10.3).

## Explainability limits for LLM systems

- A model's stated reasoning is not guaranteed to reflect the computation behind the output; do not treat it as evidence of correctness.
- Citation-grounded output (answers that quote retrieved passages) is checkable and therefore a stronger transparency mechanism.
- Measure confabulation rate on a fixed evaluation set and include it in any trust or explainability claim.
- For classical models, local and global feature attributions and counterfactual explanations help reviewers; record their limits in the model card.
