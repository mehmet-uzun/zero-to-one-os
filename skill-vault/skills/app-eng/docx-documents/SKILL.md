---
name: docx-documents
description: "Create, read or edit Word documents (.docx/.dotx): reports, letters, tracked changes (redline), comments, {{token}} template fill. Word belgesi oluştur, sözleşme düzenle, izlenen değişiklik."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# DOCX documents

Create, read and edit Word documents. A `.docx` is a ZIP of XML parts; pick the approach by task, validate the package, and look at a render before delivering.

## When to use

- Produce a report, memo, letter, contract or template as `.docx`/`.dotx`: headings, tables, TOC, page numbers, letterhead, images.
- Read or extract text from a Word file; find and replace; reorganise content.
- Tracked changes (redline): write them, list them, accept or reject them.
- Comments: add, list, reply to, delete.
- Fill `{{token}}` placeholders in a template from JSON.
- Triage a `.docx` that will not open.

## When not to use

- PDF, spreadsheet or Google Docs work; code unrelated to document generation.
- A document, page or notes with no file format named: use the dedicated document or page skill if one is offered.

## Requirements

- `docx` (npm) to create; `pandoc` to read; LibreOffice (`soffice`) and Poppler (`pdftoppm`) to render and to accept changes.
- Python 3: `defusedxml`, `lxml` (validation, unpack); optional `python-docx` for the `docx_*.py` helpers (revisions, comments, templates).
- Script paths are relative to this skill's directory. Run `python scripts/office/soffice.py --headless ...` instead of bare `soffice`; if it fails only because Unix sockets are blocked, set `OFFICE_ALLOW_SOCKET_SHIM=1` (Linux, needs `gcc`), never by default.

## Choose the approach

| Task | Approach |
|---|---|
| Create new | `docx` (npm) script, gotchas below |
| Read | `pandoc -t markdown file.docx` (add `--track-changes=all` to see redlines) |
| Edit existing | unpack, edit `word/document.xml`, pack (docx-js cannot open files) |
| Simple find/replace, table cell, paragraph edits | `python-docx` with run-aware helpers, or XML edit after `merge_runs.py` |
| List/accept/reject revisions by id | `python scripts/docx_revisions.py` |
| Comments with text anchors | `python scripts/docx_comments.py` |
| `{{token}}` template fill | `python scripts/docx_template.py tpl.docx values.json out.docx --strict` |
| Render to images | `python scripts/render_docx.py file.docx` |
| Untrusted file | `python scripts/office/inspect_package.py file.docx` first |

## Steps

### Create (docx-js)

1. `require('docx')` directly; install only if the require fails.
2. Write the script with the gotchas below, run it, then validate and render.

Gotchas:
- Page size defaults to A4. US Letter: `page: { size: { width: 12240, height: 15840 } }` (DXA, 1440 = 1 inch). Landscape: pass portrait dimensions plus `orientation: PageOrientation.LANDSCAPE`.
- Tables need dual widths: `columnWidths` on the table AND `width` on every cell, both `WidthType.DXA` (percentages break in some viewers); widths must sum to the table width.
- Shading: `ShadingType.CLEAR`, never `SOLID` (renders black).
- Lists: a `numbering` config with `LevelFormat.BULLET`; never a literal bullet character.
- `ImageRun` requires `type:` ("png", "jpg"). `PageBreak` goes inside a `Paragraph`. Never use `\n`; use separate `Paragraph`s.
- TOC needs built-in `HeadingLevel.*`; custom heading styles need `outlineLevel`.
- Rules: a paragraph bottom border, not a table. Dot leaders and right-aligned text on one line: `PositionalTab`, not dots or space padding.

### Edit an existing document

```bash
python scripts/office/inspect_package.py doc.docx            # untrusted input only
python scripts/office/safe_unpack.py doc.docx unpacked/       # bounded, no symlinks, no zip-slip
python scripts/merge_runs.py unpacked/                         # make split text findable
# edit unpacked/word/document.xml in place; do NOT reformat or pretty-print
(cd unpacked && zip -Xr ../out.docx .)                         # out.docx must not exist yet: zip updates an existing archive and keeps stale parts
python scripts/office/validate.py out.docx --original doc.docx
```

Legacy `.doc` first: `python scripts/office/soffice.py --headless --convert-to docx file.doc`.

- Replaces the `unzip` plus `find -type l -delete` step: `safe_unpack.py` rejects symlinks, escaping paths, too many entries, huge members and zip bombs. `--pretty` is for a throwaway review copy only; never pack it back.
- Word splits text across many `<w:r>` runs, so a visible phrase often is not one string in the XML. `merge_runs.py` merges adjacent runs with identical formatting (also accepts a `.docx` with `-o merged.docx`).
- `validate.py` runs XSD checks; `--auto-repair` fixes common ID and whitespace problems.

### Tracked changes

- Write: wrap runs in `<w:ins>`/`<w:del>` with `w:id`, `w:author`, `w:date`; in a deletion use `<w:delText>`. Patterns (paragraph deletion, rejecting or restoring someone else's change) are in [redlining-patterns](references/redlining-patterns.md).
- Check: `validate.py out.docx --original doc.docx --author "<name>"` reports text changed without a tracked wrapper.
- List, accept, reject by id: `python scripts/docx_revisions.py list|accept|reject|accept-all|reject-all file.docx [--id N] [-o out.docx]`. It resolves run-level insertions and deletions; paragraph-mark, row, format and move revisions are neither listed nor resolved (grep the unpacked XML for `w:rPrChange`, `w:pPrChange`, `w:moveFrom`) ([revisions-and-comments](references/revisions-and-comments.md)).
- Clean copy with everything accepted: `python scripts/accept_changes.py in.docx out.docx`.

### Comments

- Anchored to text, no XML work: `python scripts/docx_comments.py add file.docx --target "phrase" --text "note" --author "Reviewer" -o out.docx`; also `list` (with anchored text) and `delete --id N`.
- At XML level (unpacked directory or file): `python scripts/comment.py unpacked/ "Comment text"` (`--parent N` for a reply) writes the six cross-linked parts and prints the range markers to place in `document.xml`; until placed, the comment is invisible.
- Replies and resolved state live in `commentsExtended.xml`; `docx_comments.py` ignores them and adds plain top-level comments, so use `comment.py` for threaded replies.

### Template fill

`python scripts/docx_template.py tpl.docx values.json out.docx --strict` fills `{{name}}` tokens in body, tables, headers and footers, tolerates tokens split across runs, and with `--strict` exits 1 if any token is left. Output lists `filled` counts and `unfilled_tokens`.

### Package health

`python scripts/docx_validate.py file.docx` checks the ZIP, required parts, relationship targets, image magic bytes and referenced styles (exit 1 on errors). It complements, and does not replace, XSD validation in `office/validate.py`.

## Verification

1. Package: `python scripts/office/validate.py out.docx` (and `--original` when editing) passes; `docx_validate.py` exits 0.
2. Content: `pandoc -t plain out.docx` (or `--text` from the helpers) shows the expected strings and not the old ones; revisions and comments listings match intent.
3. Visual: `python scripts/render_docx.py out.docx --output-dir pages`, then view the PNGs (pages are named `page-<N>.png`). Check overflow, table widths, TOC, headers and footers.
4. Templates: `unfilled_tokens` is empty and no `{{` remains in the render.
5. Tests: `python -m unittest discover -s tests` (needs `python-docx`).

## Pitfalls

- Pretty-printing or reformatting `document.xml` changes whitespace inside text runs.
- Tracked-change tags injected inside a `<w:r>` instead of replacing it; missing `<w:delText>`; deleting a paragraph without marking its paragraph mark (leaves an empty bullet).
- Comment range markers inside a run, or a comment without markers (exists but is invisible).
- Field results (TOC, page numbers, "Page X of Y") are computed by Word or LibreOffice on open; a placeholder shows until then.
- Applying a style that is not defined raises `KeyError`; declare custom styles first. Separate numbered lists can continue numbering instead of restarting.
- Replacing a table cell's text with `cell.text = ...` resets its formatting.
- A number that appears in many places (a rate, a total): find every variant (scale, rounding, unit spelling, footnote, header, table) before editing; for decks use the number-refresh procedure in `pptx-presentations` ([number-refresh](../pptx-presentations/references/number-refresh.md)).
- Headless rendering approximates Word; fonts missing here are substituted. Say so when delivering.
- Opening a file from an outside party in Word is execution by a complex application: inspect first, treat a finding as a reason to discard.

## References

- [redlining-patterns](references/redlining-patterns.md): tracked-change and comment XML patterns.
- [revisions-and-comments](references/revisions-and-comments.md): how the helper scripts resolve revisions and comments, with limits.
