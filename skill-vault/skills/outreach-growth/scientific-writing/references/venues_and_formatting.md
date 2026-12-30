# Venues, templates, and safe formatting

## Content before presentation

This method ships no LaTeX style or demonstration paper. A polished template filled with
plausible placeholder findings compiles into a convincing but unverified document. Draft
in format-neutral Markdown with the JSON and CSV registries so incompleteness stays
visible, then move verified content into the venue's official template.

Visual polish is not evidence. Do not format a draft as submission-ready while any
verification gate is incomplete.

## Workflow

1. Create a local scaffold (`scripts/scaffold_manuscript.py`).
2. Draft and verify content in Markdown.
3. Run manifest, claim, reference, consistency, authorship, coverage, and lint checks.
4. Obtain accountable human approval.
5. Copy the verified content into the current official venue template (journal,
   conference, institution, or thesis office).
6. Re-run the checks that still apply and inspect the rendered output manually:
   conversion can change citations, symbols, tables, and references.

## Fail-closed placeholder policy

Draft markers are deliberately conspicuous: `[[TODO: ...]]`, `[CITATION NEEDED: ...]`,
`PLACEHOLDER_<key>`. The linter treats them as errors. Never replace an unresolved
marker with generic boilerplate, a guessed number, a fabricated statement, or an invented
citation.

Keep all of these until the underlying records are verified:

- `submission_ready: false` in `manuscript_manifest.json`;
- the `DRAFT: NOT FOR SUBMISSION` banner;
- explicit `missing` declaration statuses;
- incomplete human and confidentiality gates.

## Conference limits (as recorded for 2025 and 2026 calls)

Limits change every cycle. Treat this table as a starting point and confirm against the
current call for papers.

| Venue | Main-text pages | Extra for camera-ready | Notable requirement |
|---|---|---|---|
| NeurIPS 2025 | 9 | +0 | Mandatory paper checklist; lay summary if accepted |
| ICML 2026 | 8 | +1 | Broader impact statement |
| ICLR 2026 | 9 | +1 | LLM-use disclosure; reciprocal reviewing |
| ACL 2025 (long) | 8 | varies | Limitations section mandatory |
| AAAI 2026 | 7 | +1 | Strict style-file adherence |
| COLM 2025 | 9 | +1 | Language-model focus |

Common to these venues at the time recorded: double-blind review (anonymize the
submission), references outside the page limit, appendices allowed but reviewers not
required to read them, LaTeX templates.

## Starting from an official template

```text
Template setup:
- [ ] Download the current template from the venue's author instructions
- [ ] Copy the ENTIRE template directory into the paper project, not only the main .tex
- [ ] Compile the untouched template first (fix missing TeX packages before writing)
- [ ] Read the template's example content to learn its macros and float styles
- [ ] Replace content section by section, compiling after each
- [ ] Keep template examples as comments until the end; clean up last
```

```bash
latexmk -pdf main.tex
# or: pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```

| Pitfall | Problem | Fix |
|---|---|---|
| Copying only the main `.tex` | Missing `.sty` and `.bst`, no compile | Copy the whole directory |
| Editing the `.sty` file | Breaks venue formatting; can cause desk rejection | Never edit style files |
| Adding packages freely | Conflicts with the template | Add only what you need, test after each |
| Deleting examples early | Lose the formatting reference | Keep as comments until done |
| Compiling rarely | Errors pile up | Compile after each section |

Before submission remove commented-out examples, unused packages, example figures, and
any placeholder text; keep the style files, the bibliography style, and macros you use
(for example one `\newcommand{\method}{...}` for consistent naming).

## Moving a paper to another venue

Migrate content, never merge templates.

1. Start fresh from the target template.
2. Copy only content: abstract text, section bodies, figures, tables, bibliography
   entries. Never copy `\usepackage` lines, preambles, or header and footer commands.
3. Adjust to the page limit.
4. Add the target venue's required sections.
5. Update references: published versions instead of "under review", remove
   identity-revealing self-citations for blind review.
6. Compile, check the page count, and re-run the local audits.

| From | To | Page change | Adjustments |
|---|---|---|---|
| NeurIPS | ICML | 9 to 8 | Cut a page; add broader impact |
| ICML | ICLR | 8 to 9 | Room for requested experiments; add LLM-use disclosure |
| NeurIPS | ACL | 9 to 8 | NLP conventions; mandatory limitations; ethics statement |
| ICLR | AAAI | 9 to 7 | Significant cuts; strict style adherence |

Cutting pages: move detailed proofs to the appendix, condense related work, merge similar
experiments into one table, use subfigures, remove redundancy. Expanding: add the
ablations or baselines reviewers asked for, expand limitations, add qualitative examples,
all through the same evidence registries.

After a rejection, address the substantive reviewer concerns in the new version, but do
not add a "changes from previous submission" section or mention the earlier review in a
blind venue.

## Headings, typography, accessibility

- One title, logical heading levels, order preserved through conversion.
- Lists of tables or figures only when useful or required.
- Stable internal labels for tables, figures, appendices, and supplements.
- The venue's prescribed font, spacing, margins, page size, and line numbering.
- Color, weight, or position never carry meaning alone.
- Equations, symbols, units, subscripts, and superscripts survive conversion.
- Check widows, orphans, clipped content, broken links, and misplaced floats by eye.
- Alt text, captions, provenance, permissions, color independence, reading order, and
  legibility at final size (see `figures_tables.md`).

## References and declarations after conversion

References render from verified metadata. After conversion, inspect identifier links,
special characters, author order, and citation order.

Declarations come from validated records. A template never supplies a default ethics
approval, consent statement, funding source, conflict statement, author contribution,
data or code promise, or AI disclosure.

## Conversion gate

Before producing a submission format, confirm:

- no placeholder remains;
- factual and numeric claims map to verified evidence IDs;
- citations and reference identifiers pass the local checks;
- methods, results, units, denominators, and sample sizes agree;
- authorship, CRediT roles, declarations, and AI use are human-approved;
- confidentiality and venue-policy reviews are complete;
- reporting-guideline coverage was reviewed without treating it as a quality score.

## Archival handoff

Keep the verified Markdown source, the registries, the exact template version,
conversion instructions and software versions, the final rendered file, validator
outputs, and the human approval record. Do not archive sensitive source documents with a
public manuscript package unless authorization, consent, law, contracts, and policy
permit it.
