---
name: markdown-to-html-doc
description: "Convert a long Markdown document (spec, RFC, plan, report, explainer) into one HTML file with sticky TOC, scrollspy, section search and code copy. Markdown'ı HTML'e çevir, belgeyi web sayfası yap, içindekiler."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Markdown to HTML document

Turn a long Markdown file into a single-file, lightly interactive HTML page with a stdlib-only script chain: parse, render, inject. Do not hand-write the HTML.

## When to use

- A spec, RFC, plan, report or explainer of roughly 100 lines or more that people will skim, search and navigate.
- "Convert this markdown to HTML", "make this readable on the web", "give me a document with a table of contents".
- A printable or PDF-bound document (use the `paper` style).

## When not to use

- Slide decks (`---` slide boundaries, speaker notes): use the HTML slides method.
- Code-review writeups with diff blocks: use a code-review method.
- Short notes under about 100 lines: plain Markdown is enough; convert only if asked.
- Landing pages or designed layouts from scratch: this renders existing Markdown, it does not design pages.

## Requirements

- `python3` (3.9 or newer), standard library only.
- Optional: `--cdn` adds a web-font stylesheet and a syntax highlighter (external requests, disabled by default so the file works offline).
- Verify the install: `python3 scripts/convert.py --input assets/sample.md --out "$TMPDIR/md-check"` then `python3 scripts/check_output.py "$TMPDIR/md-check/doc-sample.html"`.

All commands run from this skill's folder (use the path the router gave you).

## Steps

1. **Route.** `python3 scripts/route_doctype.py --input FILE.md`. If `verdict` is `slides` or `review` with `action: route`, hand off to that method and stop. If `action` is `ask`, ask one question and recommend `document`. If `below_100_lines` is true, say plain Markdown may be enough and continue only if the user wants HTML. Never chain two converters in one go.
2. **Pick a style** (ask only if the user has a preference or the audience is unclear): `technical` (default, dense), `editorial` (long reading), `minimal`, `playful`, `paper` (print-first). Optional brand colours and fonts via a config file; see references.
3. **Convert.** `python3 scripts/convert.py --input FILE.md [--out DIR] [--style paper] [--lang tr] [--cdn]`. The output is `DIR/doc-<slug>.html` (default `./html-out`); a re-run on the same input writes `doc-<slug>-2.html` and never overwrites. The JSON summary gives input lines, output path, style, section count, features and whether external requests are used.
4. **Check.** `python3 scripts/check_output.py OUT.html --source FILE.md` (add `--allow-cdn` when `--cdn` was used). Fix any FAIL by re-running with corrected input or options, never by hand-editing the generated file.
5. **Open and spot-check** in a browser if available: TOC jumps, search hides and shows sections, copy button works, print preview hides the TOC.
6. **Deliver** a summary of at most 100 words: input line count, output path, style applied, features used (sticky TOC, scrollspy, search, copy, print CSS), whether any external request exists, and one forcing question (for example "is this for skimming, deciding or printing?").

Pipeline stages can also be run separately: `markdown_parser.py` (Markdown to JSON), `html_renderer.py` (JSON to HTML), `interactivity_injector.py` (adds behaviour; idempotent, `--features search,copycode,smoothscroll,scrollspy`). `palette_validator.py --primary "#RRGGBB"` checks brand colours (WCAG) and prints the 12 derived tokens.

## What the HTML contains

- Sticky sidebar TOC (or `toc_behavior: collapsible-top`), scrollspy with `aria-current="location"`, H2 section search filter with Esc to clear, copy button on every code block, smooth scroll.
- Headings, paragraphs, nested and task lists, GFM tables with alignment, fenced code, GFM callouts (`> [!NOTE]`, TIP, IMPORTANT, WARNING, CAUTION), blockquotes, rules, inline emphasis, strikethrough, code, links, images.
- Light and dark colour tokens, WCAG-checked contrast, reduced-motion support, print stylesheet, skip link, `lang` attribute.
- A "Table of Contents" or "Contents" section in the Markdown is dropped; the generated TOC replaces it.

Not supported: raw HTML pass-through (escaped), footnotes, definition lists, reference-style links, math. If the document needs them, say so instead of silently dropping content.

## Verification

- `check_output.py` prints all PASS (doctype, title, lang, viewport, unique ids, in-page links resolve, self-contained, no `javascript:` URLs, no template tokens, one interactivity script, print stylesheet, text contrast 4.5:1, headings preserved).
- Output heading count matches the source (minus a dropped contents section).
- Confirm with `grep -c "http" OUT.html` or the check output that no external request exists unless `--cdn` was requested.
- Not verified by the scripts: visual appearance. Render it (a browser screenshot or the office visual QA agent) before delivering to a stakeholder.

## Pitfalls

- Converting a short note or a slide deck because the user said "make it HTML".
- Hand-editing the generated HTML: the next run overwrites the fix; change the source or options instead.
- Using `--cdn` for a file that will be emailed or opened offline.
- Expecting nested content features (footnotes, raw HTML) to survive: they are escaped or ignored.
- Mixing document styles inside one deliverable set; pick one style per set.
- Brand colours that fail contrast: run `palette_validator.py` first; a WARN on the accent means small accent text will be hard to read.

## References

- [references/design-notes.md](references/design-notes.md): single-file contract, routing table, layout and palette rules, the paper (print-first) preset, config precedence.
- `assets/sample.md`: smoke-test input covering lists, tables, callouts, code, duplicate and non-ASCII headings.
