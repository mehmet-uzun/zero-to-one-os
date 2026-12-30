---
name: ai-governance
description: "Govern an AI system for regulation: EU AI Act risk class and role obligations, conformity route and technical file, ISO 42001 AIMS gap and risk register, bias/fairness audit, model card. TR: yapay zeka yönetişimi, AB Yapay Zeka Yasası, yanlılık denetimi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# AI governance

Take one AI system (or an inventory) from intake to article-cited evidence: EU AI Act tier and per-role obligations with verified dates, the conformity route and Annex IV checklist for high-risk systems, an ISO/IEC 42001 gap analysis with a gated risk register and an independent audit plan, and a significance-tested fairness audit with model card and monitoring plan.

## When to use

- A new or changed AI system needs an EU AI Act classification (prohibited, high-risk, transparency, minimal) and an obligation list for each role the organization holds (provider, deployer, importer, distributor, authorised representative, GPAI provider).
- A high-risk system needs its Art. 43 conformity route, Annex IV technical documentation checklist and evidence reuse from existing certifications.
- An organization prepares an ISO/IEC 42001 AI management system: clause 4-10 gaps, AI risk register mapped to Annex A, Statement of Applicability, 12-month internal audit plan.
- A model that affects people (hiring, credit, insurance, education, health, public services) needs a bias audit, a model card or a monitoring plan.
- An LLM or agent system needs its ethical risks recorded: goal hijack, excessive privilege, irreversible actions, memory poisoning, inter-agent trust.

## When not to use

- Personal data questions (lawful basis, DPIA, data subject requests, transfers): privacy-compliance. This skill hands the DPIA there and reuses its result.
- A serious incident or breach already happened and the question is who must be notified by when: incident-reporting-obligations.
- Non-AI management systems (ISO 27001, SOC 2, ISO 13485, NIS2 programmes) or a multi-framework programme: compliance-program. An independent mock audit: compliance-auditor.
- Building prompt-injection defenses, tool allowlists or red-team tests into an LLM app: llm-app-security. Measuring LLM quality: llm-eval-harness.
- Fixing a single nonconformity after an audit finding: capa-nonconformance.

## Requirements

- `python3` 3.8+ standard library for every script in `scripts/`. No network access, no external service.
- Web search and page fetch in the session, to verify dates and current texts on official publishers (EUR-Lex, standards bodies). Without them, every date stays marked NOT VERIFIED.
- Optional, open source: `fairlearn`, `aif360` or `aequitas` for mitigation algorithms beyond the bundled metrics.
- The ISO/IEC 42001 text is a paid standard; control titles here are paraphrased and must be checked against a licensed copy before they are quoted in audit evidence.

## Ground rules

1. No classification or obligation without the article, paragraph and annex point that produced it. Do not summarise the regulation without a citation.
2. No date in a deliverable unless its ledger entry was verified against the official text; otherwise write NOT VERIFIED next to it. Sources disagree on amended application dates; never pick one from memory.
3. Ambiguities go to a separate "Legal review required" list: Art. 5 boundary cases, Art. 6(3) derogations, substantial modification, GPAI status and compute estimates, the open-source exemption, amended dates. The skill produces evidence for a decision; it is not legal advice.

## Steps

Set `SKILL_DIR` to the folder that holds this file. Inputs and outputs live in the project's working folder, not in the skill folder.

1. **Intake.** Name the decision being made (classify, conformity route, obligation scope, AIMS gap closure, bias review, annual refresh). Collect per system: intended purpose, users and affected people, decision authority, data used, deployment context and Member States, every role the organization holds, whether a general-purpose model is involved and its training compute. For bias work also ask the five intake questions in [fairness-and-agentic-risks.md](references/fairness-and-agentic-risks.md#intake-questions).
2. **Verify the date ledger.** Open the `official_source` in [references/ai-act-ledger.json](references/ai-act-ledger.json), check Art. 111 and Art. 113 in the latest consolidated text and any amending act, then set `last_verified` and `verified_against` per entry (in a project copy passed with `--ledger` if the skill folder is read-only). Resolve the `amendment_watch` items. Re-check whenever the ledger is older than `max_age_days`.
3. **Classify.** Write `systems.json` (fields in the script header) and run:
   ```bash
   python3 "$SKILL_DIR/scripts/ai_system_risk_classifier.py" systems.json --output json > classification.json
   ```
   Order: Art. 5, Art. 6(1)+Annex I, Art. 6(2)+Annex III, Art. 6(3) (profiling always keeps it high-risk), Art. 50, minimal. Art. 50 duties stack on any non-prohibited tier. Copy every `legal_review` item to the review list. Details: [references/eu-ai-act.md](references/eu-ai-act.md).
4. **Obligations per role.**
   ```bash
   python3 "$SKILL_DIR/scripts/ai_act_obligation_tracker.py" roles.json --ledger ledger.json --strict --output json > obligations.json; echo "exit=$?"
   ```
   Exit 2 means a used date is unverified or stale, or an amendment item is open: fix step 2 or mark those dates NOT VERIFIED. Check the Art. 25(1) value-chain rule for every deployer, importer or distributor that rebrands, modifies or repurposes a system.
5. **High-risk systems: conformity route and technical file.**
   ```bash
   python3 "$SKILL_DIR/scripts/conformity_assessment_planner.py" system.json --output json > conformity.json
   ```
   Build the nine Annex IV points with an evidence path each; reuse ISO/IEC 42001 and 27001 evidence per [references/iso42001/reuse-map.md](references/iso42001/reuse-map.md). The declaration of conformity (Art. 47) is signed only after the assessment passes.
6. **AI management system (when ISO/IEC 42001 or a governance programme is in scope).**
   ```bash
   python3 "$SKILL_DIR/scripts/aims_gap_analyzer.py" evidence.json
   python3 "$SKILL_DIR/scripts/ai_risk_register_builder.py" risks.json; echo "exit=$?"     # 1 = a high/critical risk has no Annex A control
   python3 "$SKILL_DIR/scripts/aims_audit_scheduler.py" audit-scope.json --strict; echo "exit=$?"   # 1 = a quarter has no independent auditor
   ```
   Scope must include AI features in supplier services. Re-run the risk assessment after every material model change. Produce the Statement of Applicability from the register. Clause and control map: [references/iso42001/clauses-and-annex-a.md](references/iso42001/clauses-and-annex-a.md).
7. **Fairness and agent risks.** Choose metrics by the harm the decision causes and record why, then:
   ```bash
   python3 "$SKILL_DIR/scripts/fairness_metrics.py" decisions.csv --reference-group <group> --output json > bias-audit-results.json
   ```
   A four-fifths ratio below 0.8 is a signal only with a significant test; small groups are inconclusive. For LLM and agent systems walk the risk table in [references/fairness-and-agentic-risks.md](references/fairness-and-agentic-risks.md#generative-and-agentic-systems) and add each risk with its controls to the register.
8. **Write the artefacts.** Classification memo, obligation matrix, conformity plan, register, impact assessment (FRIA content where Art. 27 applies), bias audit, model card, monitoring plan and assessment report from [references/artifacts.md](references/artifacts.md). For a readiness decision run the question packs in [references/denetim-sorulari.md](references/denetim-sorulari.md) and give one of READY, GAPS IDENTIFIED, NOT READY, PROHIBITED.
9. **Hand off.** DPIA and lawful basis to privacy-compliance; the Art. 73 serious-incident clock to incident-reporting-obligations; an independent mock audit to compliance-auditor; findings that need corrective action to capa-nonconformance. The legal-review list goes to the named decision maker.

## Verification

- `python3 -m unittest discover -s "$SKILL_DIR/tests" -v` passes.
- Every tier, obligation and route in the deliverables carries an article, paragraph or annex citation; every date is either verified (ledger date and URL) or marked NOT VERIFIED.
- `ai_act_obligation_tracker.py --strict` exits 0, or the report lists each unverified date.
- `ai_risk_register_builder.py` exits 0 on the final register and `aims_audit_scheduler.py --strict` exits 0, or the open items are listed with owners.
- The fairness report states the metric choice, alpha, reference group and minimum group size, and separates signals from inconclusive groups.
- The report ends with a non-empty "Legal review required" section whenever any script emitted a legal-review flag.

## Pitfalls

- Emotion recognition is prohibited only in workplace and education contexts; elsewhere it is high-risk (Annex III point 1) with Art. 50(3) duties.
- An Art. 6(3) derogation never survives profiling of natural persons, and claiming it creates its own documentation and registration duty.
- Transparency duties are not a tier choice: a high-risk chatbot still owes Art. 50(1).
- Rebranding, substantial modification or a new intended purpose turns a deployer, importer or distributor into the provider (Art. 25(1)).
- Application dates were reported as amended by at least one source; dates from memory or from a secondary article are the most common error. Use the verified ledger only.
- ISO/IEC 42001 certification is supporting evidence, not a presumption of AI Act conformity.
- Secondary sources often misnumber Annex A controls and ISO/IEC 42001 clause 8 (which covers operational risk assessment, risk treatment and impact assessment); check against the standard.
- Fairness metrics conflict when base rates differ; reporting all of them without a choice is not an assessment.
- A risk register untouched since the last retraining or fine-tuning is out of date by definition.

## References

- [references/eu-ai-act.md](references/eu-ai-act.md): classification order, Art. 5 contexts, Annex III and the Art. 6(3) test, roles and value chain, Art. 43 routes, Art. 50, GPAI track, FRIA, Art. 72-73, penalties, GDPR interplay, legal-review list.
- [references/ai-act-ledger.json](references/ai-act-ledger.json): dated source ledger for application dates (verify before use).
- [references/iso42001/clauses-and-annex-a.md](references/iso42001/clauses-and-annex-a.md): clause evidence and common gaps, the 38 Annex A controls, register rules, audit programme, rollout.
- [references/iso42001/reuse-map.md](references/iso42001/reuse-map.md): ISMS/QMS/GDPR reuse, AI Act article to ISO/IEC 42001 map, Art. 17(1) QMS map.
- [references/fairness-and-agentic-risks.md](references/fairness-and-agentic-risks.md): intake, bias protocol, metric choice, four-fifths with significance, generative and agent risks, explainability limits.
- [references/artifacts.md](references/artifacts.md): assessment report, model card, monitoring plan, bias audit JSON.
- [references/denetim-sorulari.md](references/denetim-sorulari.md): AI Act and AIMS question packs, finding classes, verdict template (also loaded by compliance-auditor).
- `scripts/`: `ai_system_risk_classifier.py`, `ai_act_obligation_tracker.py`, `conformity_assessment_planner.py`, `aims_gap_analyzer.py`, `ai_risk_register_builder.py`, `aims_audit_scheduler.py`, `fairness_metrics.py`; each prints usage with `--help`; all except `fairness_metrics.py` (needs a CSV) run on an embedded sample without arguments.
