# Design notes

## Single-file contract

- One `.html` file: all CSS and JS inline, no sidecar folders, images only as inline data or absolute URLs the reader can reach.
- Default build makes zero external requests (system fonts, no syntax highlighter). `--cdn` adds a web-font stylesheet and a syntax highlighter that loads only the languages the page uses; if either is blocked the page falls back to system fonts and plain monospace.
- Raw HTML in the markdown is escaped, link and image URLs are limited to http, https, mailto, relative, anchor and `data:image` schemes (anything else becomes `#`).
- The page must stay complete and readable with JavaScript disabled: the TOC is plain anchors, sections are plain `<section>` elements, search and copy buttons are enhancements.

## When HTML is worth it

| Input | Decision |
|---|---|
| 100+ lines, headings, tables, code | Convert: a reader scrolls, skims and jumps by TOC |
| Under 100 lines | Advise keeping markdown; convert only if the user wants HTML |
| Slide boundaries dominate (3+ `---`, dense H1 cadence, `<!-- notes:` comments) | Route to the HTML slides method |
| Diff blocks, severity callouts | Route to a code-review method |

Routing is the deterministic score in `scripts/route_doctype.py`. Never chain two converters silently; finish one, ask before the next.

## Layout choices

- Sticky sidebar TOC for documents above roughly 800 words or four H2 sections; collapsible top TOC for short, mobile-first documents. Below 800 px the sidebar collapses to a block above the text.
- Scrollspy marks the TOC entry for the section in view with `aria-current="location"`.
- Search filters H2 sections (text match, Esc clears, a polite live region announces the count). Print CSS re-shows every hidden section.
- Heading anchors are ASCII slugs (Turkish letters transliterated, duplicates get `-2`, `-3`) so deep links survive any filesystem or chat client.

## Palette rules

- 12 tokens: bg, surface, border, text, text-muted, accent, accent-soft, code-bg, link, link-hover, success, warn.
- Body text must reach 4.5:1 on the background; link colour is walked toward 4.5:1; accent, success and warn toward 3:1. `scripts/palette_validator.py` prints the check, `scripts/check_output.py` re-measures the final file.
- A dark token set is emitted under `prefers-color-scheme: dark` unless `color_scheme` is `light` or the style is `paper`.

## Paper preset (print-first)

For documents that will be printed or exported to PDF.

- Warm off-white canvas instead of pure white; every grey leans warm.
- One ink accent. Keep the accent to about 5 percent of the surface: section links, callout rule, table header text; not body text, not large fills.
- Serif body, one heading weight (500), no italic: emphasis switches to the accent colour.
- Tabular numerals in tables so figure columns align.
- Solid hex fills for tags and callout backgrounds, never `rgba()`: print engines paint alpha fills twice and the tag turns darker than on screen.
- Shadows at most a 1 px ring or a faint soft shadow; none in print.

## Print

`@media print` hides the TOC, search and copy buttons, shows every section, forces dark text on white, avoids breaking inside code, tables, quotes and images, and keeps headings with the paragraph that follows. Users print or save to PDF from the browser; no PDF pipeline is shipped.

## Config precedence

`--config file` replaces everything; otherwise defaults, then the user-level config file, then a project-level `md-html/config.json`, later wins. `MD_HTML_NO_CONFIG=1` ignores config files. No setup wizard is required: the defaults produce a valid page.
