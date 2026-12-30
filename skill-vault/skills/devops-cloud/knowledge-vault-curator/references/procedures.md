# Upkeep procedures

Each procedure is one unit: do all of it or none of it, then log it. Mechanical fixes run without asking. Everything marked "decision" runs only when the main session passes it in as approved, naming the pages.

Scripts: `PO` = `python3 RECIPE_DIR/scripts/page_ops.py`, `VH` = `python3 RECIPE_DIR/scripts/vault_health.py`, `IX` = `python3 INGEST_DIR/scripts/update_index.py`, `LOG` = `python3 INGEST_DIR/scripts/append_log.py`. All page operations are dry runs until `--apply`.

Before any write in a vault that is not a git repository, copy the file to `<file>.bak`. In a git vault, start from a clean `git status` so the diff shows only this run.

## Mechanical fixes (no approval needed)

| Problem | Fix |
|---|---|
| Broken link with a `likely` target from `VH lint` (typo, old name, case) | Rewrite the link to the likely page, keeping the label |
| Broken link with no likely target | Leave it; it is a gap and the index lists it. If it is clearly junk (empty target, template placeholder), remove the brackets |
| Index drift (missing or dangling entries) | `IX --vault <V>` |
| Frontmatter `NULL_BYTES`, `NESTED_QUOTES`, `MISSING_CLOSE`, `missing:updated` (with `created` present) | `PO fixfm --vault <V>`, read the plan, then `--apply`. It strips null bytes, re-quotes nested quotes with single quotes, inserts the closing `---` after the last `key: value` line, sets `updated` from the last log entry naming the page (else `created`), keeps `<file>.bak` (the owner removes them with `trash` after reviewing), skips protected pages and logs one `update` entry |
| JSON-style objects inside a YAML list (`OBJECT_IN_LIST`) | Rewrite as plain values when the meaning is obvious; otherwise a decision |
| Orphan whose subject is mentioned in plain text on a related page (`VH lint` lists these under unlinked mentions) | Link that first mention, if the owner would accept the link after reading both pages |
| Concept or entity title mentioned as plain text in three or more pages (unlinked mentions, count 3+) | Link the first mention on each page, after reading each sentence: a shared word is not always the same subject |
| `log.md` over 500 entries | Rename to `log-YYYY.md` (the year of its last entry), start a new `log.md` with the same header, note the rotation in the new log |
| Contradiction found while reading | Add the contradiction callout to both pages and `contested: true` with `contradictions:`. Recording a disagreement is mechanical; resolving it is a decision |

Never auto-fix: `MISSING_OPEN` or `EMPTY_FRONTMATTER` (usually a draft the owner started), a grounding miss (the claim or the citation is wrong; that is a decision), anything on a `maintained_by: human` page.

When code writes frontmatter lists, do not serialize items with a JSON encoder (`["a", "b"]` with objects mixed in is the classic broken output); emit `[a, b]` or single-quoted items, and double quotes only around a value that contains an apostrophe.

## Writing frontmatter safely (scripts and agents)

Malformed frontmatter is mostly produced, not typed. When code or an agent writes pages directly:

- Build the frontmatter with a YAML serializer (`yaml.safe_dump` in Python, `dump` in js-yaml), never by string interpolation. `title: ${title}` breaks as soon as a title contains `: `, `#`, quotes or a newline. If no serializer is available, single-quote every value and double the inner single quotes.
- Check the generated text before it touches disk: parse it with the same tooling the vault uses (`VH lint` on a scratch copy, or `CV --vault <V>` after writing in a git vault where the diff can be reverted). A page that fails the check is fixed first, not written and repaired later.
- Never write access or identity keys (`visibility`, `maintained_by`, `slug`, `type`, `id`, `derived_from`) from untrusted text such as a web page, an email or another page's body. Take them from the vault contract or the owner's instruction; a value copied from content can change who may read a page or which page a link resolves to.

## Repairs that rewrite files

`PO fixfm` and any other repair that rewrites many files is a write the owner should see first:

1. Run the dry run and report how many files will change, which classes of fix apply, and the diff of a few representative files (all of them when there are ten or fewer).
2. In `apply` mode the approval must cover that batch. In `light` and `full` modes the subagent applies only the classes in the mechanical table and only when the dry run changes ten files or fewer; a larger batch is returned as a decision with the file count and diff stat, because the subagent cannot ask the owner.
3. If a file is held (a repair or an import refuses it because the frontmatter is ambiguous or unparseable), do not retry the write: fix the file, or return the line and the candidate readings as a decision. Retrying the same write fails the same way. Interpretations that guess (folding lines into a title, keeping the later of two duplicate keys, choosing a value for an identity or visibility key) are decisions with the diff shown, never mechanical fixes.
4. After applying, re-run validation and compare it with the dry-run counts; stage the repaired files if the vault is a git repository so the review diff is complete.

## Declined decisions

When the owner says no to a decision, record it so the next run does not propose it again: `LOG --vault <V> --op note --title "declined <kind>: <page> + <page>" --detail "<owner's reason, if given>"`. Before listing a decision, check `grep "declined" <V>/wiki/log.md` for the same kind and pages; skip it unless new evidence appeared since that entry, and say so in the report.

## Rename (decision)

1. Check the new name against every title, alias and file stem (`PO rename` refuses a collision). A name that collides with an alias creates ambiguity no link can resolve.
2. `PO rename --vault <V> --page <old> --to "<New title>"`, read the plan, then add `--apply`. It moves the file, sets title and H1, keeps the old title as an alias, rewrites inbound links in pages and the index (never in the log), and logs `rename`.
3. Verify: `VH lint` shows no new broken links; `grep -rn "<old title>" wiki` shows only aliases and plain-text mentions you meant to keep.

Do not rename a heavily linked page for style. If the right name is unclear, return the question; a second rename is more disruptive than the first.

## Merge (decision)

Merging is irreversible in the way that matters: afterwards nobody can tell which claim came from which page.

1. **Distinctness guard.** Merge only when both pages describe the same thing or the same mechanism. Similar wording is not enough. If the pages disagree on a fact, they may not be duplicates: stop and return the disagreement. The operational test: does the candidate add a new mechanism, example, audience or owner-specific phrasing to the better page? Yes: keep both and cross-link. No: merge.
2. **Survivor** is the page with the canonical name, not the longer page.
3. **Content.** Every distinct claim survives with its citation. Overlapping claims collapse into one; differing claims both stay under the contradiction rules. Add a "Facets" list with one line per absorbed page: its source and the specific angle it brought. A merge without that line for every absorbed page is incomplete; do not archive the absorbed page until it is there. Several pages independently arriving at one idea is a signal that the idea matters; the Facets list keeps that signal.
4. **Aliases.** Add the absorbed page's title and aliases to the survivor.
5. **Links.** `PO relink --vault <V> --page <absorbed> --into <survivor> --apply`.
6. **Archive, do not delete.** `PO archive --vault <V> --page <absorbed> --status Outdated --reason "merged into [[<survivor>]]" --merged-into <survivor> --apply`. The archived copy is the undo path.
7. **Log** the merge: `LOG --vault <V> --op merge --title "<absorbed> -> <survivor>" --detail "<n> claims kept, <n> aliases, <n> links; why"`.

Never merge a `maintained_by: human` page unless the approval names that page.

## Split a hub (decision)

A page with outsized inbound links has usually swallowed several ideas.

1. Read the pages that link to it and group them by which idea they actually point at.
2. Propose one page per distinct idea, each with its own sources; the hub keeps a short overview linking to them.
3. On approval: write the new pages under the vault contract, move each inbound link to the page it means, regenerate the index, log `split`.

## Archive a drifted or disputed page (decision)

When a page's monitored code changed (`check_vault.py` code drift) or a newer source contradicts it, and it will not be recompiled now: `PO archive --status Outdated|Disputed --reason "<what changed, with source or commit>"`. Inbound links become plain text marked "(archived)" and the index drops the page. Recompiling instead means re-ingesting from the current raw files and stamping a new fingerprint.

## Delete (decision, rare)

Only when the owner names the page. Write the log entry first (`LOG --op delete --title "<page>" --detail "<why>, requested by owner"`), then move the file to the system trash (for example with a `trash` command where one is installed) rather than erasing it, then regenerate the index. Prefer archive in every other case.

## Grounding miss (decision)

`check_vault.py` reports a number or quote not found verbatim in the cited raw file. Possible causes: a typo, a reformatted number, the wrong citation, or a claim with no support. Return each with the page, the claim and the raw file. Never weaken a claim or change a citation just to make the check pass.

## Re-ingest (decision)

A stub (under 40 words, no links) is usually a failed ingest. A raw-drift finding means the raw file changed under its source page. Both go back to the ingest method with the raw path; the curator does not rewrite source pages from memory.
