---
name: docs-from-code
description: "Write new reader-facing technical docs from code or restructure an existing page: README, API reference, how-to, tutorial, onboarding guide, docstrings, architecture handbook. Koddan doküman yaz, README yaz, API referansı yaz, docstring; drift düzeltme değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Docs From Code

Produce reader-facing technical documentation from the code and repository, or restructure an existing page without changing what it claims, so that every behavior statement traces to code and every example runs as written.

## When to use

- Write a README, API reference, how-to guide, tutorial, onboarding guide, architecture handbook, docstrings or code comments for code that exists.
- "Document this module", "write docs for this feature", "create a README", "generate API docs", "write an onboarding guide", "add docstrings".
- Restructure, reorder or tighten an existing page without adding new product claims (edit mode).
- Fill the critical gaps that `doc-sync` flagged in its coverage map.

## When not to use

- Docs exist and drifted after a code change: `doc-sync` (minimal patches, no rewrites).
- A proposal, RFC, design or decision doc built from the user's own context: `doc-coauthoring`.
- Doc architecture and one canonical home per fact: `docs-governance`. Creating or restructuring CLAUDE.md or AGENTS.md: `context-file-architect`.
- A persistent code wiki or codemap with a git fingerprint: `code-wiki`. A guided code tour or a before/after PR design page: `code-walkthrough`.
- Runbook, SOP or postmortem: `runbook-postmortem`. Changelog or release notes from commits: `changelog-release`.
- Diagram syntax work on its own (parse errors, type templates): `docs-text-diagrams`.
- Reviewing a doc without writing it: `doc-reviewer`.

## Requirements

- Read access to the repository; shell access to run the commands you document.
- Python 3.8+ standard library for `scripts/doccheck.py`. `$SKILL_DIR` below is the directory containing this SKILL.md; run the commands from the project root.
- Optional: the project's own doc generator and site builder (TypeDoc, Sphinx, rustdoc, an OpenAPI renderer, MkDocs, Docusaurus). Use what the project already has; do not add tooling unless asked.

## Steps

1. **Read the house rules before writing.** Extract the documentation rules from the project's instruction and contributor files (CLAUDE.md, AGENTS.md, CONTRIBUTING.md, a docs style guide) and the format of the best existing docs of the same type: heading style, voice, code fence tags, table use, link style, file locations, the doc framework and its navigation config. Project rules beat general best practice. Where the standard is ambiguous, follow the closest existing precedent and record the assumption for the handoff.

2. **Fix scope, reader and location.** Name the target (file, module, feature, whole project), the reader (role, assumed knowledge, the question they arrive with) and where the output goes. Then survey what already exists:
   - **No documentation** (nothing beyond a stub README): write directly.
   - **Existing documentation**: propose a per-file fate table and wait for approval. Columns: File, Now (`missing` or `exists, N lines`, measured), Proposed (`create`, `update`, `fold into <file>`, `split into <files>`, `leave`), Existing content (`kept`, `kept, restructured`, `moved verbatim`, `rewritten`, `dropped` with the reason in the same cell). Include rows for files you deliberately leave alone and close with the counts. On approval apply exactly the table; if a row turns out wrong, stop and re-propose that row. Template: [references/edit-existing-page.md](references/edit-existing-page.md).
   - Update an existing page rather than creating a parallel one.

3. **Research the whole, then write the parts.** Discover with glob and grep first and read selectively: manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`), entry points, config and env examples, routes and handlers, specs, tests (they show intended behavior, edge cases and real usage), and comments marked `NOTE`, `WHY` or `DESIGN`. For a large scope, a read-only exploration subagent can run this pass. Build a concept map before writing a line:
   ```
   Target:            <feature or module>
   Purpose:           <one sentence: the problem it solves>
   Key concepts:      <3-5 a reader must understand>
   Public surface:    <commands, functions, options, endpoints, env vars>
   Dependencies:      <what it needs>
   Dependents:        <what relies on it>
   Edge cases:        <from tests and code>
   Design decisions:  <non-obvious why choices>
   ```
   Report: "Researched N files; K public surface items, M concepts, J design decisions."

4. **Gate the content type.** If a generator owns a reference page (OpenAPI spec to rendered reference, docstrings to API pages, CLI help to option tables), do not hand-write that page: it diverges from the source or the next build overwrites it. Fix the source (spec, docstring, annotation) and regenerate with the project's tool; hand-write only the guide parts. When an ask mixes both, split it and say so.

5. **Partition by the four documentation types.** Tutorial (learning by doing), how-to (a task for someone who knows the basics), reference (complete, accurate description), explanation (why it works this way). Not every entity needs all four:

   | Entity type | Tutorial | How-to | Reference | Explanation |
   |---|---|---|---|---|
   | Feature a user interacts with | yes | yes | yes | maybe |
   | CLI command or flag | maybe | yes | yes | no |
   | Internal module or architecture | no | no | yes | yes |
   | Config option | no | yes | yes | no |
   | Design pattern or philosophy | no | no | no | yes |
   | API endpoint | maybe | yes | yes | no |
   | Multi-step workflow | yes | yes | no | maybe |

   Output the plan as a matrix of entity by type, marking `new`, `update` or `inline`. More than 5 new documents: confirm before writing.

6. **Write reference first, then explanation, how-to, tutorial.** Reference fixes the vocabulary the other types use. Templates and per-type rules: [references/diataxis-templates.md](references/diataxis-templates.md). Document-specific rules:
   - README: [references/readme.md](references/readme.md)
   - API reference and integration handoff: [references/api-reference.md](references/api-reference.md)
   - Onboarding guide: [references/onboarding-guide.md](references/onboarding-guide.md)
   - Long-form architecture handbook: [references/handbook.md](references/handbook.md)
   - Docstrings and code comments: [references/code-comments.md](references/code-comments.md)
   - Diagrams: [references/diagrams.md](references/diagrams.md)

7. **Tie every claim to code.** Keep three kinds of statement apart:
   - **Confirmed behavior**: read in the code or observed by running it. Keep the evidence (`path:line` or symbol) in your notes; handbook-style docs cite it in the text.
   - **Intent**: what tickets, specs or the user say the code should do. Never present it as shipped behavior. Where code and intent disagree, the code wins for behavior claims; flag the mismatch.
   - **Inference**: anything you had to guess. Mark it while drafting (`TBD`, `[?]` or an HTML comment), collect all of them into one consolidated question list, and ask once.

   Never invent endpoints, flags, defaults, versions, owners or dates. Unknown values stay `TBD`.

8. **Make examples real.** Use the project's actual commands (manifest scripts, Makefile targets), real field names and real types, defaults and constraints ("a string, max 256 chars, matching `^[a-z-]+$`", not "a string"). Every code block carries a language tag; show expected output when it is not obvious. Run every command and example you include, or mark it explicitly as illustrative. Tutorials reach a first visible result within 3 steps. In onboarding guides, execute each setup command.

9. **Link and register.** Cross-link the types: each reference links its how-to, each how-to its reference, tutorials both. Add new pages to the README, docs index and the framework's navigation config: a file in the right folder is not yet discoverable. Every new page is reachable within two clicks from the README. Link to existing docs instead of repeating them.

10. **Strip before handoff.** Remove internal planning notes, roadmap speculation, ticket discussion, drafting comments, generated timestamps and tool signatures from the shipped text. Assumptions and open questions go to the PR description or the handoff note, not into the docs.

11. **Check.** Run the gates under Verification and `scripts/doccheck.py`. For an independent pass, run `doc-reviewer` in a separate context.

12. **Hand off.** List each file created or updated with its type and a one-line description, the gate results, open questions and remaining `TBD`s. Stage files by name only (never `git add -A`); commit or push only when the user asks.

**Edit mode** (an existing page, no new claims) follows [references/edit-existing-page.md](references/edit-existing-page.md): diagnose into style, structure, technical-correction and additions buckets; one change type per commit; lock deep-linked heading anchors before moving anything; agree the target heading tree before touching the file; correct a claim only when leaving it would lead the reader to a wrong outcome; a missing warning is an addition, not a correction; when the diff grows large, offer a split and let the user decide.

**Optional agent-readable format.** For docs that agents read more than humans, mark unverified statements with `[?]`, write each known failure as a Symptom / Cause / Fix block, and open the document with a two-line reading note saying which blocks are authoritative. Details at the end of [references/diataxis-templates.md](references/diataxis-templates.md).

## Verification

Accuracy gate:
- [ ] Every example and command ran and produced the output shown, or is marked illustrative.
- [ ] Every API description matches the actual signature, types and defaults.
- [ ] Every behavior claim traces to `path:line` or a symbol; inferences are flagged and listed.
- [ ] No reference to a renamed or removed entity.

Completeness gate:
- [ ] Reference covers 100% of the scoped public surface. Compare routes, exports, specs and integration tests against the docs to catch undocumented items.
- [ ] How-tos cover the top 3 tasks a reader would attempt.
- [ ] Tutorials reach a working result in 3 steps or fewer.
- [ ] Explanations name the trade-offs, not only the choices.

Voice gate:
- [ ] Written for a smart reader who has not seen the code; jargon glossed on first use.
- [ ] Present tense, active voice, second person in instructions ("You can now...", not "The system provides...").

Mechanical checks:
```bash
python3 "$SKILL_DIR/scripts/doccheck.py" links README.md docs/      # relative links and #anchors resolve
python3 "$SKILL_DIR/scripts/doccheck.py" mermaid README.md docs/    # accTitle/accDescr, no %%{init}, no inline style
python3 "$SKILL_DIR/scripts/doccheck.py" secrets --staged           # no live-format credentials in added doc lines
python3 "$SKILL_DIR/scripts/doccheck.py" selftest                   # the checker itself works
```
Each prints `path:line: CODE message` and exits 1 on findings. Add `--root <site-root>` to `links` to resolve site-absolute paths such as `/docs/x`. Also run the project's own doc build in strict mode when it has one (for example `mkdocs build --strict`). Frameworks that create anchors from components rather than headings can produce false `L002` findings; confirm those with the framework's link checker.

## Pitfalls

- Writing before reading the code produces docs that describe half the feature. Research is not optional.
- Mixing types: tutorial narration inside a reference page, or reference tables interrupting a how-to.
- Paraphrasing names: use the exact field, flag and endpoint names from the code.
- Placeholder commands ("run the appropriate command") instead of the project's real commands.
- Hand-editing generated reference pages instead of fixing the source and regenerating.
- Restating what code obviously does; comments explain why, and an undocumentable function is a refactor signal to report.
- Creating a new file when an existing page should be updated, or leaving a new page out of the navigation.
- Shipping drafting notes, `TBD` markers the user never saw, or internal ticket context in published docs.
- A live-format credential in an example; use clearly fake placeholders.

## References

- [references/diataxis-templates.md](references/diataxis-templates.md): reference, explanation, how-to and tutorial templates with per-type rules; ADR sections; optional agent-readable format.
- [references/readme.md](references/readme.md): four README types, section checklist, question sets per task, skeletons.
- [references/api-reference.md](references/api-reference.md): endpoint and function reference format, cross-cutting sections, integration handoff document.
- [references/onboarding-guide.md](references/onboarding-guide.md): reconnaissance, architecture mapping, convention detection, guide template.
- [references/handbook.md](references/handbook.md): long-form handbook skeleton, reading paths, materiality test, scope by project size.
- [references/code-comments.md](references/code-comments.md): required coverage by comment location, per-language formats, edge-case documentation.
- [references/diagrams.md](references/diagrams.md): Mermaid defaults, type selection, accessibility, `.mmd` pairing.
- [references/edit-existing-page.md](references/edit-existing-page.md): fate table, edit buckets, anchor locking, outline-first restructuring, wrong-outcome test.
- `scripts/doccheck.py`: `links`, `mermaid`, `secrets`, `selftest`.
