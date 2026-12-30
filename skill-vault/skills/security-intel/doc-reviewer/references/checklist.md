# Documentation review checklist

Apply the sections that match the scope. Report only what you can quote; everything else goes to verification notes.

## 1. Scope and classification

- Doc type per page: tutorial (ordered path to an outcome), how-to (task for a reader already mid-work), reference (lookup, exhaustive about its own subject), explanation (concepts and rationale), troubleshooting (symptom to fix).
- Audience and the outcome the reader expects after reading.
- Brownfield (existing docs, keep information architecture and links stable) or evergreen (wording must survive routine product changes).
- Full-repository reviews cover both instruction files and product docs: `docs/**`, README trees, `.md`, `.mdx`, `.mdc`, `.rst` sources and the docs framework config.

## 2. Bounded inventory (before the deep read)

- Keep it to a few search rounds. Output: a coverage map, a list of missing or broken paths with exact file paths, and unresolved blockers.
- List instruction files and aliases (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `.cursor/rules/*`, `.agents/`, similar) and docs surfaces.
- List framework config files found (static site generator config, `docs.json` or nav files, `conf.py`, `mkdocs.yml` or equivalent).
- Run `scripts/check_links.py` on the scope. Report hard failures only: missing file, missing anchor.
- Check that named commands exist: package manager scripts, make targets, CLI subcommands and flags.

## 3. Instruction and contributor files

- Persona, scope and tool boundaries are explicit; "always / ask first / never" boundaries exist where the project expects them.
- Command examples are concrete, use repository paths, and actually exist; flag root-level commands that only work inside one module.
- One canonical file holds the shared policy; aliases point to it instead of restating it. Duplicated policy across files bloats every session and drifts.
- No conflicts between nested instruction files, between instruction files and contributor docs, or between instructions and the codebase.
- Referenced entry points (README, index pages, scripts) exist.
- Contributor guide: issue and PR flow complete, local setup and lint or test commands accurate, review criteria stated. Flag an oversized guide that should be split into linked pages.
- Glob-scoped rule files are minimal and scoped; tool-specific surfaces express the same core policy, not divergent guidance.

## 4. Product documentation surfaces

- Root and module READMEs and `docs/**` together cover the product; no orphan page that only search can reach unless the project accepts that.
- Framework-native sources match the files the framework actually builds from.
- No stale commands, missing prerequisites or broken cross-links in any source format.
- Pages that should be split (topic outgrew the page, sidebar overflow, deep nested subsections sharing little with the rest) or merged (two thin pages on one task).
- Generated reference is not hand-edited; findings about it point to the generator input (spec, schema, docstring).

## 5. Framework config and path mapping

- Read the framework config first; resolve paths relative to the declaring file or config, not to the repository root by habit.
- Verify two maps separately:
  - config or nav entry to file: the file exists
  - config, nav or routing to URL path: the published route is valid and consistent
- Label each mismatch: `missing file`, `stale route`, `wrong base path`.
- Renamed or moved headings: grep the whole repository (not only the docs tree) for `#<slug>` links to them; product UI and other sites often deep-link into docs anchors.

## 6. Accuracy (wrong-outcome gate)

- Change or flag a claim only when leaving it would make a reader hit an error, get a different result than the page promises, or decide on a false fact.
- Not a defect: imprecise but harmless phrasing, a claim you would word differently, an accurate but not newest way of doing something.
- A stale-looking value you cannot verify in code: verification note for the author.
- A missing safeguard (no warning before a destructive step, missing prerequisite): `add` finding.
- Read code samples in document order; the reader pastes top to bottom. Check that each sample is complete in its stated context and that omitted parts are marked.
- Claims nothing executes (limits, defaults, positioning) still need a code read.
- Unsafe patterns taught by an example (secret in a command line, disabled TLS verification, world-writable permissions) are blocking.

## 7. Structure

- Funnel: what and why first, then a quickstart or the main task, then next steps.
- One job per page; a section serving two types is split rather than filed under the larger half.
- Procedures are numbered and not interrupted by long background; background goes before or after the procedure group.
- Headings are descriptive and claim-carrying where possible; a reader can predict the section from its heading. Single generic headings ("Overview", "Notes", "Caveats") are weak.
- Heading case is consistent within a page.
- Each major section opens with a sentence that says what it covers; long pages have a short intro that links the major groups and says when to use each.
- Critical information is not trapped in an image or buried in a paragraph; warnings and gated features are callouts.
- Every image has alt text that describes what the image shows (labeled parts, relationships, values), checked against the image itself, not a repeat of the nearby heading.
- Connective text is selective; not every adjacent section needs a link.

## 8. Writing quality

Use the project's style guide; when none exists use [prose-rubric.md](prose-rubric.md). Minimum checks:

- Concise, scannable paragraphs; one idea per paragraph.
- No ambiguous pronouns reaching back several sentences; terms defined on first use.
- Examples executable and correctly scoped.
- Tone directive and technical, not hand-wavy or promotional.

## 9. Brownfield mode

- Compatibility with the existing information architecture and conventions.
- Anchors, redirects and cross-doc links still resolve after the change.
- Onboarding and task-completion paths did not regress.
- Changed terminology was propagated everywhere it appears, intentionally.

## 10. Evergreen mode

- No date-stamped or brittle wording without a version scope ("currently", "new", "recently", "as of this release").
- Owner and refresh signal present (owner, last reviewed, review cadence) where the project tracks them.
- Recommendations remain valid after routine product evolution.
- Deprecation and migration guidance exists for removed or renamed behavior.

## 11. Locales (when docs exist in several languages)

- The source-of-truth language and parity policy are declared.
- Changed sections were compared across locales for drift in steps, order, warnings, prerequisites, version notes and limits.
- Intentional divergence has a stated reason and low user impact; partial parity carries a reader-visible status note.

## 12. Severity guide

| Severity | Use when | Examples |
|---|---|---|
| Blocking | Reader is harmed or blocked: wrong outcome, unsafe instruction, broken required path | wrong flag, missing file in nav, destructive command without warning, secret in a sample |
| Non-blocking | Reader is slowed or confused but reaches the right outcome | buried warning, mixed page type, hedges, weak headings |
| Verification note | You could not confirm either way | value that needs the author, sample not executed, external system state |

## 13. Output order

1. Blocking issues (file, required fix, evidence)
2. Non-blocking improvements
3. Verification notes (done and pending)
4. Patterns and security notes
