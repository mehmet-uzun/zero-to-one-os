---
name: privacy-compliance
description: "Personal data protection under KVKK, GDPR, UK GDPR, CCPA: records of processing, lawful basis, DPIA, data subject requests (DSAR), cross-border transfer, DPA clauses, PII risk in code. TR: kişisel veri, KVKK uyumu, ilgili kişi başvurusu, yurt dışı aktarım."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Privacy compliance

Assess and operate personal data protection across KVKK, the EU GDPR, the UK GDPR and the CCPA/CPRA: regime choice, records of processing, lawful basis per purpose, DPIA, data subject requests with ledger-driven deadlines, transfer mechanisms and impact assessments, processor clauses, consent records and personal-data risks in code, ending in article-cited findings and a prioritised roadmap.

## When to use

- An organization, product or system processes personal data and needs a compliance assessment, a gap list or due diligence against one or more of these regimes.
- Building or refreshing the record of processing activities (GDPR Art. 30) or the KVKK processing inventory.
- Choosing or documenting a lawful basis, running a legitimate interests assessment, designing consent records or cookie consent.
- Screening and writing a DPIA, including mapping one activity to several regimes.
- Handling a data subject request (access, erasure, rectification, portability, objection) from intake to closed file.
- Moving data to another country: mechanism choice, transfer impact assessment, KVKK standard contract.
- Reviewing a processor or service-provider agreement, or scanning a code base for personal data in logs, indefinite retention, disabled deletion or tracking without consent.

## When not to use

- A breach or security incident already happened and the question is who must be notified, where and by when: incident-reporting-obligations (this skill only keeps the breach register and the letter content).
- An AI system's EU AI Act class, conformity or bias audit: ai-governance (it hands DPIA work back here).
- Negotiating a whole contract (liability, commercial terms) beyond its data protection clauses: contract-review. Periodic review of an existing vendor: vendor-risk-review.
- A multi-framework management-system programme (ISO 27001, SOC 2): compliance-program. An independent mock audit: compliance-auditor.
- Implementing encryption, access control or secret storage in code: the relevant engineering skill; this skill only flags the gap.

## Requirements

- `python3` 3.8+ standard library for every script in `scripts/`. No network, no external service. `dsr_tracker.py` uses `git check-ignore` when its data file sits inside a repository.
- Web search and page fetch in the session, to read current official texts (EUR-Lex, mevzuat.gov.tr, the KVKK Authority, legislation.gov.uk, the California legislature and agency). Without them, mark claims "not verified".
- Optional: a named-entity recognition library for finding personal data in unstructured text, and a PDF-to-text converter for policies and contracts. Neither is needed for the bundled scripts.

## Ground rules

1. Cite the article and paragraph for every finding and every obligation. Quote the official text when a conclusion turns on wording.
2. Periods for requests come from `references/source-ledger.json`; an unverified entry is reported as NOT VERIFIED. Breach clocks are never stated here: they belong to incident-reporting-obligations.
3. Pending proposals (for example the EU digital omnibus proposal) stay labelled "not in force" in the ledger and are never applied.
4. Store the minimum: case references instead of names or e-mail addresses in trackers; mask personal data in every report; keep request files outside repositories or git-ignored.
5. The result is evidence for a decision by the controller, the DPO or counsel, not legal advice.

## Steps

Set `SKILL_DIR` to the folder that holds this file; keep inputs and outputs in the project's working folder.

1. **Applicability and regimes.** Establish entities, establishments, target markets, monitoring and representatives; pick the regimes and read their jurisdiction files in [references/yargi/](references/yargi/README.md). Verify the ledger entries you will rely on: `python3 "$SKILL_DIR/scripts/dsr_tracker.py" periods`.
2. **Record of processing.**
   ```bash
   python3 "$SKILL_DIR/scripts/ropa.py" template > ropa.json            # or: ropa.py parse --input policies/ > ropa-draft.json
   python3 "$SKILL_DIR/scripts/ropa.py" validate --ropa ropa.json --regime gdpr; echo "exit=$?"   # also --regime kvkk
   python3 "$SKILL_DIR/scripts/ropa.py" report --ropa ropa.json --output register.md
   ```
   A parsed draft is keyword extraction only; confirm every field with the process owner. Exit 1 means a required field, lawful basis, special-category condition, transfer mechanism, retention period or DPIA reference is missing.
3. **Lawful basis and consent.** One basis per purpose; legitimate interests with a written three-part test ([templates.md](references/templates.md#legitimate-interests-assessment)); special categories with an Art. 9(2) condition or the KVKK Art. 6 ground; consent designed per [consent-and-privacy-by-design.md](references/consent-and-privacy-by-design.md).
4. **DPIA.**
   ```bash
   python3 "$SKILL_DIR/scripts/dpia_generator.py" --template > dpia-input.json
   python3 "$SKILL_DIR/scripts/dpia_generator.py" --input dpia-input.json --output dpia.md
   ```
   Screening: Art. 35(3), the authority's list, two or more of the nine EDPB criteria. Score risks, plan measures, re-score residual risk; high residual risk means prior consultation (Art. 36). One document, a section per regime: [dpia.md](references/dpia.md).
5. **Data subject requests.**
   ```bash
   python3 "$SKILL_DIR/scripts/dsr_tracker.py" add --regime kvkk --type access --subject-ref CASE-1042
   python3 "$SKILL_DIR/scripts/dsr_tracker.py" checklist --id DSR-0001
   python3 "$SKILL_DIR/scripts/dsr_tracker.py" list --due-within 7
   ```
   Calendar-month periods for GDPR and UK GDPR, day periods for KVKK and CCPA; extension once and only inside the first period; a pause moves the deadline only where the ledger marks it statutory. Method, exemptions and redaction: [dsar-lifecycle.md](references/dsar-lifecycle.md). Data file: default per-user state path; set `DSR_TRACKER_FILE` for a shared, access-controlled location.
6. **Transfers.** For each destination pick the mechanism and write the transfer impact assessment ([transfers.md](references/transfers.md)); record it in the register's `transfers` with `tia_ref`. KVKK standard contracts are notified to the Authority.
7. **Processors.** Check each agreement against [dpa-clauses.md](references/dpa-clauses.md) (GDPR Art. 28(3)(a)-(h), KVKK Art. 12(2), CCPA contract terms).
8. **Personal data in code.**
   ```bash
   python3 "$SKILL_DIR/scripts/pii_code_scan.py" <repo> --format json > pii-scan.json; echo "exit=$?"
   ```
   Findings are masked leads (personal data in logs, indefinite retention, disabled deletion, third-party sends, hard-coded secrets, tracking without a consent reference, card, IBAN and TCKN numbers that pass their checksums). Triage fixtures; there is no compliance score.
9. **Breach readiness.** Check detection, escalation, the register of all breaches and the communication templates ([templates.md](references/templates.md#breach-communication-to-data-subjects)); per-incident clocks and recipients go to incident-reporting-obligations.
10. **Findings and roadmap.** Use the phase structure and finding format in [assessment-workflow.md](references/assessment-workflow.md); for a readiness decision run the question pack in [denetim-sorulari.md](references/denetim-sorulari.md) and give AUTHORITY-READY, GAPS IDENTIFIED or NOT READY, with an "Outside counsel required" section.

## Verification

- `python3 -m unittest discover -s "$SKILL_DIR/tests" -v` passes.
- `ropa.py validate` exits 0 for the final register (or each remaining error has an owner and date in the roadmap).
- Every DPIA has the four Art. 35(7) sections, a residual risk per high risk and a recorded prior-consultation decision.
- `dsr_tracker.py report` shows no overdue open requests, or each one is escalated; every period used is verified in the ledger or marked NOT VERIFIED in the deliverable.
- Every transfer in the register has a recognised mechanism and, where required, an impact assessment reference.
- Every finding cites an article and paragraph; reports contain no unmasked personal data.

## Pitfalls

- Treating the GDPR Art. 30(5) small-organization exemption as real for regular customer or employee processing.
- Listing several lawful bases for one purpose "to be safe", or switching to legitimate interests after consent is withdrawn.
- KVKK: merging the information notice with the consent text, asking for explicit consent where another condition applies, and forgetting VERBIS, the inventory and the retention and destruction policy.
- Counting a month as 30 days for GDPR, or extending after the first period has passed.
- Erasure that skips processors, replicas or backups restored later.
- Assuming a US recipient is covered by the Data Privacy Framework without checking its certification and scope.
- Logging only notified breaches; Art. 33(5) wants all of them.
- Applying proposed amendments as if they were law.
- Copying source examples that build SQL with string formatting or hold credentials in code; the retention pattern here uses allow-listed names and parameters.

## References

- [references/assessment-workflow.md](references/assessment-workflow.md): nine-phase article-by-article assessment, priority scale, verification checklist.
- [references/dpia.md](references/dpia.md): screening, process, ten-category risk matrix, multi-regime mapping, checklist.
- [references/dsar-lifecycle.md](references/dsar-lifecycle.md): intake, identity, clock, search hygiene, exemptions, response package, audit trail, regime differences.
- [references/transfers.md](references/transfers.md): GDPR Chapter V path, impact assessment steps, UK and KVKK routes, red flags.
- [references/dpa-clauses.md](references/dpa-clauses.md): Art. 28(3) checklist, KVKK and CCPA contract content, red flags.
- [references/consent-and-privacy-by-design.md](references/consent-and-privacy-by-design.md): consent validity, append-only consent model with events, cookie rules, design patterns, retention job.
- [references/templates.md](references/templates.md): balancing test, request letters, breach communication fields, rights comparison table.
- [references/denetim-sorulari.md](references/denetim-sorulari.md): "show me" question pack and verdict template (also loaded by compliance-auditor).
- [references/yargi/](references/yargi/README.md): KVKK, EU GDPR, UK GDPR, CCPA files on one template.
- [references/source-ledger.json](references/source-ledger.json): request periods with basis, source and verification date; pending proposals marked not in force.
- `scripts/`: `ropa.py`, `dpia_generator.py`, `dsr_tracker.py`, `pii_code_scan.py`; `--help` on each.
