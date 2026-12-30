---
name: scientific-writing
description: "Write or audit scientific manuscripts with claim-evidence mapping: paper, abstract, grant proposal, response to reviewers, thesis chapter; citation verification, no fabricated references, reporting guidelines, IMRaD. Türkçe: bilimsel makale, hibe metni, hakem yanıtı, atıf doğrulama."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Scientific writing

Draft, revise, and audit scientific manuscripts, grant proposals, and reviewer responses so that every factual or numeric statement traces to verified evidence, nothing is invented, and only accountable humans approve submission.

All paths below (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md. Resolve them from there, for example `D=<that directory>; python3 "$D/scripts/lint_manuscript.py" --help`.

Drafting, evidence verification, and submission approval are separate stages. Generated fluency is never evidence, AI is not an author, and the human authors own every scientific decision [SW-S01, SW-S03].

## When to use

- Drafting or revising a manuscript section: abstract, introduction, methods, results, discussion, limitations, declarations.
- A thesis chapter, technical report, or conference paper that must be traceable to data and sources.
- A grant proposal or funder narrative.
- A response to reviewers, a rebuttal, or a resubmission to another venue.
- Checking citations in a scientific draft: fabricated, misattributed, or retracted references.
- Choosing a reporting guideline (CONSORT, PRISMA, STROBE, TRIPOD+AI, ARRIVE and others) and recording coverage.
- Preparing a submission: venue limits, template, declarations, authorship, AI-use disclosure.

## When not to use

- Searching and synthesizing many papers into a review or related-work survey: use `literature-review`.
- Looking up records in scholarly indexes or checking a `.bib` file against registries: use `open-data-lookup` (this method calls it for the fetch step).
- Fact-checking a non-scientific draft: use the `claim-verifier` agent.
- Blog posts, articles, newsletters, or popular-science pieces: use `long-form-writing`.
- Removing AI-writing tells from general prose: use `ai-writing-pattern-editor`. For scientific text it loads `references/scientific_register.md` from here.
- Testing whether readers stay with a draft: use `simulated-reader-test`.
- Generating figures, diagrams, or images: out of scope; this method only checks displays for provenance and accuracy.

**Composition:** Stage 2 (drafting) of the [writing quality chain](../../../skills/ai-writing-pattern-editor/references/writing-quality-chain.md); the AI-pattern cleanup pass loads `references/scientific_register.md` from here, and it runs once.

## Requirements

- No dependency for the guidance itself.
- Optional local tools: Python 3.11+ standard library only (`scripts/`). They are offline, make no network calls, read no environment variables, reject symbolic links, and never echo manuscript text.
- Optional citation lookups use keyless public metadata APIs (registration agencies and open indexes) with `curl`; they send identifiers or titles only.
- A TeX distribution (for example `latexmk`) only when compiling a venue's official LaTeX template.

## Non-negotiable rules

**Confidentiality.** Do not send unpublished manuscripts, peer-review or editorial material, sensitive or restricted data, personal health information or other personal data, proprietary content, or source documents to an external service without (1) explicit authorization from a person or body empowered to grant it and (2) a documented review of journal, institutional, funder, consent, ethics, contractual, legal, and data-use policy. When either is unclear, keep processing local and use the minimum metadata. Removing obvious names is not de-identification. See `references/authorship_ai_confidentiality.md`.

**No fabrication.** Never invent or complete:

- citations, references, DOI, PMID, PMCID, ISBN, URLs, or quotations;
- results, data values, denominators, sample sizes, units, effect estimates, uncertainty, statistical tests, or significance claims;
- methods, materials, protocol details, software versions, analysis choices, or deviations;
- registrations, approvals, consent, ethics statements, participant details, or dates;
- authors, author order, CRediT roles, acknowledgments, or permissions;
- funding, sponsor roles, conflicts, data or code availability, or AI disclosures.

Use an explicit missing, unverified, or not-applicable state (`[[TODO: ...]]`, `[CITATION NEEDED: ...]`). Never substitute plausible boilerplate.

**Evidence binding.** Every factual or numeric claim maps to verified evidence IDs. A human verifier opens the source, confirms the proposition and locator, checks bibliographic metadata, and records who verified it and when. Search snippets, generated summaries, memory, and another work's bibliography help discovery but verify nothing. See `references/evidence_workflow.md`.

**Scientific fidelity.** Preserve uncertainty and alternative explanations. Distinguish confirmatory, exploratory, descriptive, and post hoc work. Keep methods and results consistent. Reconcile units, denominators, sample sizes, populations, time points, and labels. For binary trial outcomes report group event counts and denominators plus absolute and relative effects with uncertainty when the guideline requires them; keep risk difference (percentage points), relative risk, and odds ratio distinct, and never infer an absolute effect without the baseline risk. Report negative, null, adverse, unexpected, failed, and inconclusive findings that belong to the study record. Do not convert association into causation or non-significance into equivalence.

**Human gates.** Only accountable humans resolve scientific ambiguities, approve author order and declarations, approve external disclosure or transfer, set `submission_ready` to true, remove the draft banner, and authorize submission.

## Steps

1. **Intake.** Obtain or mark unresolved: document type, study design, stage, audience, target venue or funder; current author instructions with access date; protocol, registration, analysis plan, amendments; scope of the section; existing source manifest and claim registry; methods, results, tables, figures, supplements; authorship and declaration records; confidentiality class and authorized processing boundary; data, code, and repository constraints. Do not ask for restricted material when metadata or a local user-run audit is enough.

2. **Agree the contribution.** Write the paper's contribution in one sentence and confirm it with the authors before drafting. If it cannot be stated in one sentence, the framing is not ready (see `references/imrad_structure.md`).

3. **Set up the workspace.** For a new draft, generate the fail-closed scaffold:

   ```bash
   python3 scripts/scaffold_manuscript.py --output-dir ./draft-workspace \
     --document-id local-draft --study-design randomized_trial --guideline consort-2025
   ```

   It never overwrites, creates the manuscript, five registries, and a manifest with `submission_ready: false`, and fills them with placeholders the linter rejects.

4. **Select reporting guidance** by actual design and article type, then open the current official statement, checklist, explanation document, extensions, and venue instructions:

   ```bash
   python3 scripts/select_reporting_guidelines.py select --study-design randomized_trial
   ```

   The selector is non-scoring and dated; it never certifies compliance. For ML conference papers, the venue's paper checklist plays this role. See `references/reporting_guidelines.md`.

5. **Build the evidence record.** Give `E` IDs to sources (`source_manifest.json`), `C` IDs to claims (`claims.csv`, storing a hash of the claim text, not the text), and `N`, `M`, `O`, `R` IDs to numeric facts, methods, outcomes, and results (`consistency_manifest.json`). Do not mark a source verified until an accountable human has opened it. Keep one claim per physical Markdown line: the hash binds the whole line after removing claim and evidence markers and collapsing whitespace. After a wording change, re-verify the claim first, then update its hash (exact normalization in `references/evidence_workflow.md`).

6. **Add citations through the fetch flow, never from memory.** Search an index, confirm the work in two independent sources, retrieve the entry programmatically (for example BibTeX by DOI content negotiation), confirm the claim in the opened source, then register it as unverified until a human checks it. If any step fails, insert `[CITATION NEEDED: ...]` or `\cite{PLACEHOLDER_<key>}` and list every such item for the user. Lookups send identifiers or titles only. See `references/citation_integrity.md`.

7. **Outline from evidence only.** Objective; section purpose; claim and evidence IDs; method and result IDs; analysis intent and uncertainty; unresolved conflicts and missing information; applicable reporting topics. Unsupported content goes to an unresolved-issues list, not into prose.

8. **Draft without adding facts.** Turn the verified outline into venue-appropriate prose and keep every marker (`[claim:C001] [evidence:E001,E002]`). Describe methods as performed; present results in the declared order and analysis population; separate results from interpretation unless the venue combines them; keep conclusions within design, population, and uncertainty; write the abstract last and mirror the main text. Deliver a complete draft from what is verified, with open questions attached to the draft, instead of blocking on every section; stop and ask only when the venue is unclear, framings conflict, or results look inconsistent. See `references/imrad_structure.md` and `references/writing_principles.md`.

9. **Reconcile methods and results.**

   ```bash
   python3 scripts/check_consistency.py consistency_manifest.json
   ```

   Resolve every mismatch by hand. A changed value may be a legitimate analysis-set difference, but name it; never silently normalize.

10. **Verify claims and citations.**

    ```bash
    python3 scripts/validate_manifest.py source_manifest.json --kind source --require-verified
    python3 scripts/audit_claims.py manuscript.md claims.csv source_manifest.json
    python3 scripts/check_references.py source_manifest.json
    ```

    The reference checker validates syntax and duplicates without network access; a human still compares every identifier and quotation with the opened source.

11. **Validate authorship and disclosures.** Apply the venue's authorship criteria (the local validator implements ICMJE-style gates and a local guarantor record, not every venue policy); CRediT roles describe contributions and do not define authorship [SW-S19]. If AI was used, humans verify all affected content and disclose tool and purpose per current venue policy [SW-S01, SW-S02]. Never generate a disclosure from assumptions.

    ```bash
    python3 scripts/validate_authorship.py authorship.json
    ```

12. **Review declarations and open-science statements one by one:** ethics and consent, registration and protocol, funding and sponsor role, conflicts, contributions and acknowledgments, data, code, materials, and protocol availability, AI use. Be as open as rights permit and record actual access conditions. See `references/research_integrity_open_science.md`.

13. **Check figures and tables only when warranted.** Each retained display links to source data, code, transformations, and evidence IDs; values reconcile with prose and registries; units, denominators, sample sizes, uncertainty, and analysis population are stated; alt text and non-color cues exist. See `references/figures_tables.md`.

14. **Record guideline coverage** (addressed with locations, not applicable with rationale, or missing), then complete the official checklist with actual manuscript locations:

    ```bash
    python3 scripts/select_reporting_guidelines.py check reporting_coverage.json
    ```

15. **Register pass.** Edit for the scientific register and score the prose (five dimensions, revise below 35/50) without changing meaning, numbers, meaningful hedges, or markers. See `references/scientific_register.md`.

16. **Lint and hand over for approval.**

    ```bash
    python3 scripts/validate_manifest.py manuscript_manifest.json --kind manuscript
    python3 scripts/lint_manuscript.py manuscript.md --manifest manuscript_manifest.json
    ```

    The linter reports issue codes and line numbers without echoing text and fails on any placeholder, including citation placeholders. Sensitive-content warnings need manual review and are not a de-identification certificate. Then move verified content into the venue's official template (`references/venues_and_formatting.md`) and hand the human gates to the authors.

**Grants and reviewer responses** follow the same steps with the additions in `references/grants_and_reviews.md`: a criteria map against the funding call, planned work kept in the future tense, a comment-by-comment response matrix, registries revised before prose, and no compliance with a request that would fabricate, hide, or overstate.

## Verification

- `lint_manuscript.py` exits 0 on the final manuscript: no `[[TODO`, `[CITATION NEEDED`, or `PLACEHOLDER_` marker remains.
- `audit_claims.py`, `check_consistency.py`, `check_references.py`, `validate_authorship.py`, and `validate_manifest.py --require-verified` exit 0, or every remaining finding is listed for the authors with its ID.
- Every citation added in this session has a fetched record, a second-source confirmation, and a human verification entry, or is reported as a placeholder.
- The report to the user lists unresolved items, placeholders, and human gates still open; `submission_ready` is still false unless a human set it.
- The script self-test passes: `python3 -m unittest discover -s tests -v` from this directory.

## Pitfalls

- **Writing a reference from memory.** It looks right and is often wrong in authors, year, or venue. Fetch it, or leave a placeholder.
- **Treating a fetched record as support.** Existence is not support; the claim must be confirmed in the opened source.
- **Filling a gap to make prose flow.** A plausible number, approval ID, or sample size is fabrication. Leave the marker.
- **Polishing before verifying.** A formatted PDF hides that the evidence record is incomplete.
- **Smoothing hedges away.** A register edit that removes real uncertainty changes the science.
- **Abstract drift.** An abstract written first or edited last often disagrees with the main text; reconcile through the consistency registry.
- **Checklist as quality score.** Passing coverage means topics were recorded, not that the study is sound or compliant.
- **Leaking confidential material** through a lookup or an external tool; only identifiers and titles leave the machine.
- **Stale policy facts.** Guideline versions, venue limits, and AI policies change; dates in this method are as recorded, so re-check the live pages.

## References

| File | Load when |
|---|---|
| `references/evidence_workflow.md` | Building or auditing the registries and claim markers |
| `references/citation_integrity.md` | Adding, fetching, verifying, or formatting citations |
| `references/writing_principles.md` | Drafting any section: fidelity, numbers, limitations |
| `references/imrad_structure.md` | Section structure, contribution, abstract, related work |
| `references/scientific_register.md` | Register edit, AI-pattern cleanup, prose score |
| `references/reporting_guidelines.md` | Choosing and recording reporting guidance |
| `references/figures_tables.md` | Any figure, table, caption, or alt text |
| `references/authorship_ai_confidentiality.md` | Authorship, CRediT, AI disclosure, confidentiality |
| `references/research_integrity_open_science.md` | Availability statements, corrections, null results |
| `references/journal_policies.md` | Recording venue or funder policy |
| `references/venues_and_formatting.md` | Templates, conference limits, venue conversion |
| `references/grants_and_reviews.md` | Grant proposals, reviewer responses, rebuttals |
| `references/cli_reference.md` | Script options, inputs, exit codes, self-test |
| `references/source_ledger.md` | Sources behind the policy and guideline statements (`SW-S` IDs) |
