# Cross-framework reuse, evidence pool and program health

Use this when two or more frameworks run at once. With a single framework, work
directly from its file in `references/frameworks/`.

## When to orchestrate

| Situation | Orchestrate? |
|---|---|
| One framework only | No; use the framework reference |
| Two or more frameworks in parallel | Yes |
| Adding a framework to an existing program | Yes, map reuse against what already exists |
| Planning the annual audit calendar across certifications or reports | Yes |
| A new AI system or product line that triggers several regimes | Yes |
| Acquiring a business with a different compliance posture | Yes, for gap mapping |

Do not orchestrate before one framework operates maturely: reuse presumes the
anchor framework's evidence is solid. Reuse mapping never replaces per-framework
diligence, and binding regimes (regulations) are sequenced before voluntary schemes.

## Integrated management system pattern

When several management-system standards apply (ISO 27001, ISO 42001, ISO 13485,
ISO 9001, ISO 14001), run one integrated system on the shared high-level structure:

- one scope statement covering every standard, with standard-specific boundaries;
- one policy set with framework-specific overlays;
- one document and record control procedure;
- one internal audit programme covering all standards over the certification cycle;
- one management review covering every standard's required inputs
  (`references/integrated-management-review.md`);
- one CAPA loop with framework-tagged nonconformities (`capa-nonconformance`);
- framework-specific evidence kept under the common index.

## Mapping confidence

`scripts/cross_framework_mapper.py` assigns each framework citation to a theme with:

- **HIGH**: the same artefact normally serves both (for example one periodic access
  review record for ISO 27001 A.5.15/A.5.18 and SOC 2 CC6.2/CC6.3);
- **MEDIUM**: the artefact serves after a framework-specific overlay (for example an
  ISMS supplier procedure extended with AI-specific clauses);
- **LOW**: concept overlap only; build a separate artefact (for example a DPIA is not
  an ISMS risk assessment).

The densest reuse is usually between ISO 27001 and SOC 2, and from ISO 27001 into
NIST CSF, NIS2 Article 21 measures and the HIPAA Security Rule. Device frameworks
reuse document control, internal audit, management review, training and CAPA from
any certified management system, but design control, clinical, technical
documentation and vigilance evidence is mostly new. Published overlap percentages
vary by source and scope; do not plan on a single number.

## Evidence pool

Collect once, cite many times. Each artefact carries one accountable owner, an
audit trail (who created, who approved, when), a retention basis from the document
register, and a freshness window. `scripts/evidence_pool_generator.py` ranks
artefacts by reuse leverage (count of HIGH and MEDIUM framework-theme mappings).

Build order that usually works:

1. **First:** risk register, asset inventory, policy set, access reviews.
2. **Next:** centralized logging, supplier register with agreements, training
   records, cryptographic records, internal audit and management review records.
3. **Then:** data inventory, continuity exercises, DPIAs, vulnerability records,
   change records, incident log with reviews, physical security records.
4. **Last:** framework-specific artefacts (Statement of Applicability, SOC 2 system
   description, technical documentation, design files, AI impact assessments).

Freshness defaults (the approved control frequency wins):

| Artefact | Refresh | Treat as stale when |
|---|---|---|
| Risk register, asset inventory | Quarterly | Older than about 90 days without review |
| Access reviews | Each scheduled cycle | A cycle is missed |
| Incident log and reviews | Continuous; review after closure | Review overdue |
| Supplier reviews | Annual per critical supplier | Older than 12 months |
| Training records | Annual and at onboarding | Completion below the target |
| Policies | Annual review | Older than 12 months without review |
| DPIAs | New or changed processing | Processing changed without update |
| Continuity exercises | Annual | Older than 12 months |

Record `collected_on` and `max_age_days` in the evidence manifest so
`validate_evidence_manifest.py --as-of <date>` reports stale entries.

Anti-patterns: framework-specific artefacts built before shared ones; separate
evidence stores per framework; the same evidence renamed for each auditor;
one-off collection "for the audit"; joint ownership without one accountable owner.

## Evidence pool quality and the meta-audit

Healthy signs: no orphan controls (every in-scope control has evidence), no unowned
artefacts, no stale evidence, retention basis recorded for every series. Once a year
sample about 10% of artefacts (exists, owned, fresh) and about 10% of controls (each
has evidence), check retention both ways (kept too long, deleted too early), and
confirm every enabled framework is represented.

## Program health signals

Review the program, not only the controls, when any of these appear:

- evidence-collection effort grows by more than half year over year;
- surveillance audits or report fieldwork stack in the same weeks;
- stale-evidence entries or orphan controls are non-zero;
- the same finding recurs across frameworks or audit cycles;
- an audit's findings are mostly critical (destructive audit or failing program) or
  entirely observations (audit too shallow); investigate the audit method first.

These are prompts for review, not targets to manufacture.

## Integrated audit calendar

- One audit programme document covering all frameworks, with risk-based frequency
  and coverage of every clause and applicable control within each certification
  cycle.
- One auditor pool with an independence matrix: for each auditor, what they own
  (cannot audit) and what they are competent to audit. Track independence across
  frameworks, not only within one.
- Schedule internal audits ahead of the matching external audit, and the integrated
  management review after the audit results exist.
- Pre-audit checklist per framework: scope confirmed, independence verified, prior
  open findings reviewed, documents assembled in advance, auditees briefed, mock
  audit run (`compliance-auditor`), cross-framework impact considered, plan
  circulated in advance.

Cross-framework finding impact: when a finding is raised, the auditor records which
other frameworks cite the same evidence (from the mapper output). Examples: an
access-review finding under ISO 27001 normally affects SOC 2 CC6; a supplier finding
affects SOC 2 CC9.2 and GDPR Article 28 processor management; a design-control
finding under ISO 13485 affects MDR technical documentation; a personal-data breach
triggers ISO 27001 incident evidence and, for AI systems, AI Act incident review.
