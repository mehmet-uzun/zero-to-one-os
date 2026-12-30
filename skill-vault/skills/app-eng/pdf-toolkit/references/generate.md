# Generating PDFs

Pick the route by source:

| Source | Route | Why |
|---|---|---|
| Structured data, report with tables and images, no styling needs | `scripts/pdf_create.py` (reportlab) | Deterministic, no browser |
| HTML or Markdown with real styling | `scripts/html_to_pdf.py` (headless browser) | CSS print layout, page breaks, fonts |
| Math, bibliography, journal or poster layout | LaTeX, see `latex.md` | Typesetting quality |
| Hand-written layout or drawing | reportlab canvas | Full control |

## reportlab spec route

```bash
python3 scripts/pdf_create.py spec.json -o out.pdf
```
Spec elements: `heading`, `paragraph`, `table`, `image`, `pagebreak`; optional `title` and `author`; page numbers are added. Never use Unicode sub/superscript characters (digits like the subscript two) in reportlab text: built-in fonts lack the glyphs and they render as black boxes. Use `<sub>` and `<super>` tags inside Paragraph text. For canvas text, adjust font size and position by hand. Non-Latin text needs a registered TrueType font.

## HTML or Markdown route

```bash
python3 scripts/html_to_pdf.py doc.md out.pdf --page-size A4 --margin 20mm
python3 scripts/html_to_pdf.py report.html out.pdf --strict      # CI mode
```
- Requires a Chromium-family browser (Chrome, Chromium, Edge, Brave); set `PDF_BROWSER` to a specific binary.
- Offline by default: remote images, CSS `url()`, `srcset` and SVG `href` are replaced by a visible `[image blocked: ...]` placeholder. `--allow-network` opts in.
- `--strict` exits 3 on any missing, remote or out-of-tree asset; use it whenever the PDF is a deliverable.
- stdout carries only the output path, so it can be captured: `OUT=$(python3 scripts/html_to_pdf.py in.md)`.
- Wide diagrams: put them in a section with `@page wide { size: A4 landscape }` and `page: wide` in CSS, or give the image `max-width: 100%` and check readability on the rendered page.
- CSS that helps: `break-inside: avoid` on tables, figures and code; `break-after: avoid` on headings; a `@page` rule for size and margins. Fonts: Helvetica or Arial on macOS and Windows; install Liberation Sans on Linux; emoji need a color-emoji font.
- The browser sandbox stays on. A container running as root cannot start it: set `PDF_NO_SANDBOX=1` for that run, and only for HTML you trust.
- Input HTML is rendered by a real browser: `<script>`, `<iframe>`, `<object>` and `<link>` tags are not sanitized, so render only HTML you wrote or reviewed.

## Verification

```bash
python3 scripts/pdf_check.py out.pdf --pages 3 --size 595x842
python3 scripts/pdf_page_image.py out.pdf --pages 1-2 --dpi 100 --out-dir check/   # then look at the PNGs
python3 scripts/pdf_read.py out.pdf --text                                      # copy-paste sanity: words must be intact
```
- Page count and size match intent; no clipped tables or images at the right edge.
- Extracted text reads as words, not as spaced letters.
- Remote assets were blocked or intentionally allowed; no placeholder left unnoticed.
