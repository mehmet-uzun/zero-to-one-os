# Citation formats per output target

The ledger is format-agnostic: `sources.py render --style ...` emits the block,
this file says where it goes and what the inline marker looks like. Every
rendered line ends with the source kind in parentheses: `(web)`, `(mcp)`,
`(file)`, `(db)` or `(archive, snapshot YYYY-MM-DD)`.

## Markdown / chat answers

Inline `[n]` immediately after the sentence. Block at the end:

```
## Sources

[1] https://example.com/a - Page title (web)
[2] file:docs/q3-report.pdf#p12 - Q3 report (file)
```

`--style plain` gives a bare `Sources:` header for chat replies where a
markdown heading would be noise. For Turkish documents pass
`--heading Kaynaklar`; `verify` and `--replace-in` recognise both headings.

## PDF via LaTeX

Use `--style footnotes` and map each id to `\footnote{}` at first use, or keep
numeric markers and emit an endnotes section. For a bibliography-shaped report,
`--style bibtex` writes `@misc` entries keyed `source<N>`; cite them with
`\cite{source3}` and let BibTeX render the list.

Do not mix: either numeric `[n]` plus a Sources section, or `\cite{}` plus
BibTeX. Two numbering systems in one document is worse than none.

## Word (.docx)

Real footnotes are preferred over inline brackets in prose documents intended
for human editing; reviewers expect Word footnotes. Keep the ledger ids as the
footnote numbers so `verify` still works on a markdown source of truth, and
generate the .docx from that markdown.

## Slides (.pptx or HTML decks)

Inline `[n]` in the bullet, one "Sources" slide at the end rendered with
`--style plain`. Never put a URL in a body bullet: it wrecks the layout and
cannot be clicked in a projected deck.

## Spreadsheets (.xlsx, .csv)

Add a `source` column holding the id, plus a `Sources` sheet built from
`render --style plain`. Do not paste URLs into data cells.

## Wiki / multi-page output

Per-page Sources block, ids shared across pages from one ledger. Because ids
are ledger identities, `[7]` means the same source everywhere in the wiki; that
consistency is the reason not to reset the ledger between pages of one build.

## Academic papers

Export with `--style bibtex` into `references.bib` only for web and file
sources you consulted. Scholarly works (journal articles, preprints, datasets)
need real bibliographic metadata, not `@misc` URL entries: resolve them by DOI
or arXiv ID and check them with the open-data-lookup library method
(reference verification mode). The ledger's job ends at producing verified
locator entries; venue formatting is not its domain.

## Code and config artifacts

No citations inside generated code. If provenance matters, put it in the
commit message, the PR body, or a doc header, not in comments scattered
through source.
