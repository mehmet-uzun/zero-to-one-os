---
name: compliance-program
description: "Set up or maintain a management-system compliance program across frameworks (ISO 27001, SOC 2, ISO 13485/14971, MDR, NIS2, HIPAA): scoping, gap analysis, evidence pool, cross-framework control mapping. TR: uyum programı, boşluk analizi, kontrol eşleme, sertifikasyona hazırlık."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Compliance program

Set up and run a compliance program for one or more management-system, attestation and regulatory frameworks, and produce draft evidence reviews that an authorized human assesses.

This is a router: `SKILL.md` holds the boundary, the shared workflow and the tool contract; framework depth lives in `references/frameworks/`, and every tool is a local, standard-library structural check.

## Boundary

The skill and its scripts cannot:

- certify, accredit or attest anything, issue or validate a certificate or report, or predict an audit, assessment or inspection result;
- decide legal or regulatory applicability, device classification, entity classification (for example NIS2), reportability, conformity route or market access;
- set risk-acceptance criteria, judge whether a control, method or residual risk is adequate, or replace management, the quality or security owner, legal counsel, regulators, notified bodies, certification or accreditation bodies, or the CPA firm;
- infer implementation, conformity or readiness from a template, filename, keyword, document count, percentage or script result.

Label every output **Draft evidence review for authorized human assessment** and name the lane it was prepared for. Keep undetermined applicability as a `HUMAN_DECISION_REQUIRED` blocker; never resolve it yourself.

ISO, IEC and AICPA publications are copyrighted: cite clause or criterion identifiers, never reproduce requirement text, and keep licensed checklists out of prompts and shared repositories.

## When to use

- Scoping which frameworks are candidates for an organization and who decides.
- Gap analysis against ISO 27001, SOC 2, NIST CSF, NIS2, HIPAA, ISO 13485, ISO 14971, FDA QMSR, EU MDR, ISO/IEC 17025 or ISO 15189.
- Building or refreshing the controlled document and record register, the source ledger, the evidence manifest and a shared evidence pool.
- Mapping controls across frameworks to collect evidence once.
- Preparing integrated management review inputs and the annual audit calendar.
- Preparing for certification Stage 1/2, a SOC 2 Type 1/2 period, an FDA inspection, a notified body audit or an accreditation assessment.

## When not to use

- AI management systems, EU AI Act classification, model governance: `ai-governance`.
- Personal-data obligations (KVKK, GDPR, CCPA), DPIAs, data-subject requests: `privacy-compliance`.
- An independent mock or internal audit of the program: the `compliance-auditor` recipe (separate context; nobody audits their own work).
- A single nonconformity, complaint or audit finding that needs root cause and CAPA: `capa-nonconformance`.
- Incident and breach notification deadlines: `incident-reporting-obligations`.
- Periodic review of existing vendors and SaaS suppliers: `vendor-risk-review`.
- Contract clauses, DPAs as contracts, NDAs: `contract-review`.

## Frameworks and lanes

Read the framework file **before** preparing evidence. Each carries its edition to confirm, lane, evidence domains and failure modes.

| Framework | Profile key | Lane | Reference |
|---|---|---|---|
| ISO/IEC 27001 | `iso-27001` | Certification | `references/frameworks/iso27001.md` |
| SOC 2 | `soc-2` | Attestation (CPA firm opinion) | `references/frameworks/soc2.md` |
| NIST CSF 2.0 | `nist-csf` | Voluntary; no lane of its own | `references/frameworks/nist-csf.md` |
| NIS2 | `nis2` | National supervision | `references/frameworks/nis2.md` |
| HIPAA | `hipaa` | Regulator enforcement | `references/frameworks/hipaa.md` |
| ISO 13485 | `iso-13485` | Certification | `references/frameworks/iso13485.md` |
| ISO 14971 | `iso-14971` | Supports a declared lane | `references/frameworks/iso14971.md` |
| FDA QMSR | `iso-13485` + QMSR check | FDA inspection | `references/frameworks/fda-qmsr.md` |
| EU MDR | `eu-mdr` | EU conformity assessment | `references/frameworks/eu-mdr.md` |
| ISO/IEC 17025 | `iso-17025` | Accreditation | `references/frameworks/iso17025.md` |
| ISO 15189 | `iso-15189` | Accreditation | `references/frameworks/iso15189.md` |

Lane confusion causes more substantive errors than missing documents: organizations are certified, laboratories are accredited, SOC 2 yields an opinion, and no certificate displaces a regulator. Read `references/assurance-lanes.md` once per engagement.

## Steps

Each step ends with a gate. Do not start the next step until the gate's evidence exists.

1. **Screen candidate frameworks.** Copy `assets/templates/company-profile-template.json` outside the skill, have the accountable owner fill each fact with `true`, `false` or `null`, then run:
   ```bash
   python3 scripts/framework_selector.py profile.json --output selector.json
   ```
   Candidates, reuse anchors and a suggested sequence (binding regimes first) come back; `null` facts leave frameworks `undetermined` with `HUMAN_DECISION_REQUIRED`. Frameworks handled by `ai-governance` or `privacy-compliance` are marked `handled_by`.
   **Gate:** an authorized owner records the applicability decision for every candidate and undetermined framework.

2. **Freeze the source baseline.** For every standard, regulation, guidance and scheme in scope, record publisher, title, edition or version, authorized location, access date, currency-review date, owner, impact assessment and approval. Start from `references/source-ledger.md`; entries under "Additions at component build" were not re-verified and must be confirmed. Never use search snippets as controlled requirements, and never silently move to a newer edition that a regulation has not incorporated.
   **Gate:** each in-scope source has an approved ledger entry.

3. **Declare scope and owners.** Pick the intake template for the profile and validate it:
   ```bash
   python3 scripts/validate_scope_intake.py intake.json --standard iso-27001
   ```
   | Profiles | Template |
   |---|---|
   | `iso-13485`, `iso-14971`, `eu-mdr` | `scope-intake-template.json` |
   | `iso-27001`, `soc-2`, `nist-csf`, `nis2`, `hipaa` | `organization-scope-intake-template.json` |
   | `iso-17025` | `laboratory-scope-intake-template.json` |
   | `iso-15189` | `medical-laboratory-scope-intake-template.json` |

   Templates fail closed by design; copy and complete them with controlled evidence. One lane purpose per intake.
   **Gate:** exit 0, or every remaining finding is an accepted, owned blocker.

4. **Inventory documents and records.** Build an explicit register; never count procedure names or scan keywords.
   ```bash
   python3 scripts/audit_document_records.py register.json
   ```
   The register can declare a document numbering pattern, electronic signature manifestation (printed name, date-time, meaning) and the electronic systems holding records (audit trail, unique IDs, validation). See `references/evidence-architecture.md`.
   **Gate:** every document and record series has owner, status, approval, source and an approved retention basis.

5. **Map reuse across frameworks** (two or more frameworks). Copy `assets/templates/program-template.json`, list the frameworks an owner decided to pursue, then:
   ```bash
   python3 scripts/cross_framework_mapper.py program.json --output overlap.json
   python3 scripts/evidence_pool_generator.py program.json --output pool.json
   ```
   Build HIGH/MEDIUM-confidence evidence once and cite it everywhere; LOW means a new artefact. Plan from `references/cross-framework-reuse.md`.
   **Gate:** every artefact in the pool has one accountable owner and a freshness window.

6. **Review implementation by sampling records.** A procedure describing an activity is not evidence that it happened. For each domain the profile declares, sample records across time, sites, products or systems and risk, and record what you sampled and what you did not. Use the framework reference and `references/gap-analysis-checklist.md`.
   **Gate:** each reported domain cites sampled record IDs.

7. **Run the lane-specific checks that apply.**
   | Check | When |
   |---|---|
   | `scripts/check_traceability.py matrix.json` | Device lanes: risk, design, production and post-market links (not metrological traceability) |
   | `scripts/risk_criteria_check.py risk-file.json` | Device risk files and FMEA; applies only criteria an authorized person approved |
   | `scripts/check_supplier_controls.py suppliers.json` | Any lane with critical suppliers, outsourced processes, calibration providers or referral labs |
   | `scripts/check_qmsr_transition.py qmsr.json` | US device lane |
   | `scripts/control_matrix_builder.py --categories security,... --format md` | SOC 2 starting matrix to tailor |
   | `check_capa.py` and `capa_tracker.py` in `capa-nonconformance` | Any lane: corrective action and effectiveness gates |

   For a calibration supplier, bind the purchased measurand, range, method and location to the provider's dated accreditation scope and its calibration and measurement capability (CMC), and record the certificate's reported uncertainty separately: a scope CMC is not the uncertainty of the delivered calibration. Coverage and suitability stay with the authorized technical owner.

   Pending or ineffective CAPA effectiveness blocks closure; high-risk supplier controls stay blocked until risk-based controls are evidenced.
   **Gate:** blockers have owners and dates.

8. **Assemble the evidence manifest and gap view.** One declared purpose per manifest; relative paths to local JSON or Markdown evidence only.
   ```bash
   python3 scripts/validate_evidence_manifest.py manifest.json --standard soc-2 \
     --base-dir /path/to/controlled-export --verify-files --as-of 2026-09-30 --output manifest-report.json
   python3 scripts/gap_analyzer.py manifest.json --standard soc-2 \
     --base-dir /path/to/controlled-export --verify-files --as-of 2026-09-30 --output gap-report.json
   ```
   Entries with `collected_on` and `max_age_days` are checked for staleness against `--as-of`; a recorded SHA-256 that no longer matches is evidence drift. A domain absent from `expected_domains` is `not-assessed`, which is not a not-applicable decision. Status vocabulary: `not-assessed`, `evidence-missing`, `evidence-incomplete`, `evidence-present-for-human-review`, `not-applicable-approved`. An entry-level structural finding (for example a hash mismatch) keeps its domain at `evidence-incomplete`; read the report-level findings too, since a domain label never establishes file authenticity or substantive adequacy. Never convert these into a percentage.
   **Gate:** stale entries, hash mismatches and missing domains have actions.

9. **Prepare the integrated management review and audit calendar.** Collect every standard's inputs in one package and record decisions per standard (`references/integrated-management-review.md`). Plan internal audits with an independence matrix and schedule them before the matching external audit. Check program health signals (effort growth, stacked audits, stale evidence, orphan controls, recurring findings).
   **Gate:** review held, decisions owned and dated.

10. **Hand off for authorized review.** Present: declared frameworks, lanes and unresolved applicability decisions; the source baseline; evidence sampled and its limits; structural findings grouped by process and risk; actions, CAPA and owners with dates; approval state; and the authorized party that owns the next decision (certification body, accreditation body, CPA firm, regulator, notified body, or management). For an independent rehearsal, hand the scope to the `compliance-auditor` recipe.

For multi-market regulated products, plan sequencing with `references/regulatory-strategy.md`. For a controlled quality or management-system manual, follow `references/quality-manual-guide.md` with `assets/templates/quality-manual-template.md` and `assets/templates/procedures/document-control-procedure-template.md`.

## Tool contract

All scripts in `scripts/`:

- use the Python standard library only, read only local files, and make no network requests;
- reject symbolic-link inputs, duplicate JSON keys, non-finite numbers, oversized or over-nested input and unsafe evidence paths;
- refuse an unlisted `--standard` (exit 2) instead of falling back to a default;
- never read the system clock: freshness uses `--as-of` or `metadata.review_date`, so output is deterministic and sorted;
- never overwrite an existing report without `--force`;
- exit `0` when no structural finding exists for the supplied fields (not a compliance result), `1` when findings exist, `2` for invalid or unsafe input.

Run `python3 scripts/<name>.py --help` for each interface. Copy templates outside the skill before editing; never edit a distributed template into a purported approved record. `local_path` and `evidence.location` values point to the user's controlled export, never to skill files.

## Verification

- `python3 -m unittest discover -s tests -v` passes from the skill folder (templates fail closed, unlisted standards are refused, the selector, mapper, pool, matrix builder, freshness, numbering and risk checks behave as specified).
- Every applicability decision in the intake has an owner, rationale, source and approval; no `HUMAN_DECISION_REQUIRED` was removed without one.
- The manifest validator and gap analyzer reports for the declared profile are attached, with stale, drift and missing-domain findings either closed or owned.
- The output title is "Draft evidence review for authorized human assessment" with the lane named, and it lists what was sampled and what was not.

## Pitfalls

- **Certified versus accredited versus attested.** "ISO 17025 certified", "SOC 2 certified" and "HIPAA certified" are category errors.
- **Certificate as regulator substitute.** ISO 13485 certification does not exempt from FDA inspection; ISO 15189 does not satisfy CLIA; ISO 27001 is not NIS2 compliance.
- **Legacy references.** Citing removed QSR section numbers, NIST CSF 1.1 categories or 2013-edition Annex A controls as current requirements.
- **Counting instead of sampling.** A document register or a procedure list is not implementation evidence.
- **Scores.** Readiness percentages hide unequal, conditional evidence; report structural findings with owners instead.
- **One manifest, many purposes.** Two lanes need two manifests with two scopes and two sets of limitations.
- **Criteria fitted to results.** Risk-acceptance criteria approved after the analysis, matrix cells moved per project, or labeling-only risk reduction where design options existed.
- **Stale evidence.** An artefact that existed last year but missed this cycle is an effective gap.
- **Retention by rule of thumb.** There is no universal retention period; each record series needs an approved basis.

## Requirements

- Python 3.11 or newer, standard library only. No credentials or network access for any bundled tool.
- Optional: read-only access to the user's own systems for automated operating evidence (`references/automated-evidence.md`), with tokens supplied through environment variables or the tool's own login. The skill works fully without it.

## References

- `references/assurance-lanes.md`: what each lane decides; titling rule.
- `references/source-ledger.md`: dated sources with last-verified dates; build additions to confirm.
- `references/evidence-architecture.md`: documentation and record hierarchy, fail-closed register.
- `references/gap-analysis-checklist.md`: fail-closed review questions and status vocabulary.
- `references/cross-framework-reuse.md`: integrated system, mapping confidence, evidence pool, program health, audit calendar.
- `references/integrated-management-review.md`: inputs across standards, templates, response matrix, authority boundaries.
- `references/regulatory-strategy.md`: multi-market sequencing for regulated products.
- `references/quality-manual-guide.md`: controlled manual development.
- `references/automated-evidence.md`: optional read-only evidence collection.
- `references/frameworks/`: one file per framework.
- `references/audit-questions/`: question packs used by `compliance-auditor` (SOC 2, ISO 27001, ISO 13485 and FDA QMSR).
