---
name: pptx-presentations
description: "Create, read or edit PowerPoint files (.pptx/.potx): build a deck, fill a template, add or delete slides, update chart data, refresh numbers. PowerPoint sunumu hazırla, slayt ekle, şablondan deste."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# PPTX presentations

Build and edit PowerPoint files. A `.pptx` is a ZIP of XML parts: create with `pptxgenjs`, edit or fill templates at XML level or with `python-pptx`, validate the package, then look at renders.

## When to use

- Create a deck, pitch deck or presentation file.
- Read or extract text, notes, tables or chart data from a `.pptx`/`.potx`.
- Edit an existing deck: replace text, add, delete, duplicate or reorder slides, patch chart data, swap an image, set notes or footers.
- Fill a branded template; refresh numbers across a deck; audit a generated deck's geometry.

## When not to use

- Slides that live in a browser (HTML decks): use `html-slides`. Story structure and narrative: use `deck-storyline`.
- PDF-only output or word-processing files.

## Requirements

- Create: `pptxgenjs` (npm). Read, thumbnails, clean, validate: `markitdown[pptx]`, `Pillow`, `defusedxml`, `lxml` (pip). Optional `python-pptx` for the edit CLIs and the geometry checks; optional `react-icons`, `react`, `react-dom`, `sharp` for icon rasterising.
- LibreOffice (`soffice`) and Poppler (`pdftoppm`) for rendering. Use `python scripts/office/soffice.py ...` rather than bare `soffice`. If it fails only because Unix sockets are blocked, set `OFFICE_ALLOW_SOCKET_SHIM=1` (Linux, needs `gcc`); never by default.
- Script paths are relative to this skill's directory.

## Choose the approach

| Task | Approach |
|---|---|
| Create new | `pptxgenjs` script, gotchas below |
| Read content | `markitdown deck.pptx` (blocks under `<!-- Slide number: N -->`); shape dump `python scripts/extract_pptx.py deck.pptx` |
| Layout overview | `python scripts/thumbnail.py deck.pptx deck-thumbs` (always pass the prefix) |
| Edit existing or template | unpack, edit `ppt/slides/slideN.xml`, pack; or `python scripts/pptx_edit.py` |
| Fill `{{tokens}}` | `python scripts/pptx_from_template.py tpl.pptx out.pptx --values v.json` |
| Fill by shape | `scripts/inventory.py` then `scripts/replace.py` ([template-filling](references/template-filling.md)) |
| Update chart data | `python scripts/pptx_edit.py deck.pptx --chart-data spec.json` |
| Update figures across the deck | [number-refresh](references/number-refresh.md) |
| Validate | `python scripts/office/validate.py out.pptx [--original src.pptx]` |
| Geometry gate | `python scripts/verify_layout.py out.pptx` |
| Untrusted file | `python scripts/office/inspect_package.py file.pptx` before opening |

## Steps

1. Establish audience, decision, slide count, language and brand palette. If the source is a template, inspect it first (below).
2. Create or edit with the matching route.
3. Run `validate.py`, then the geometry gate when the build is scripted.
4. Content QA: `markitdown out.pptx` for missing content, typos, order, and leftover placeholders.
5. Render and inspect every slide; fix, re-render only changed slides, and stop after 3 rounds with an explicit note on what remains.
6. Deliver with the caveat that headless rendering is not PowerPoint.

## Creating with pptxgenjs: gotchas

- Set `pres.layout` before adding slides. Default `LAYOUT_16x9` is 10 x 5.625 inches (`LAYOUT_WIDE` is 13.33 x 7.5). Coordinates past the edge are written, not clamped.
- Hex colours: never `#`, never 8 digits (both corrupt the file). Translucency: `transparency: 0-100` on fills and images, `opacity: 0.0-1.0` on shadows; each is ignored on the other.
- pptxgenjs mutates option objects in place: never share one `shadow` or options object across two `add*` calls.
- Shadow `offset` must be >= 0 (negative corrupts the file); cast upward with `angle: 270`.
- `letterSpacing` is ignored; the option is `charSpacing`.
- Lists: `bullet: true` per item, never a literal bullet character; `breakLine: true` on every item except the last; space with `paraSpaceAfter`, not `lineSpacing`.
- One `new pptxgen()` per output file. `rectRadius` works only on `ROUNDED_RECTANGLE`. Gradient fills are unsupported: use a gradient image as background.
- Text boxes have internal padding; set `margin: 0` when text must align with a shape or line at the same x.
- Speaker notes: `slide.addNotes("...")`, once per slide, never a text box on the slide.
- Keep charts native with `addChart()` (array of `{type, data, options}` for combos). Style them: `showTitle` and `title`, `showValue: true` with `dataLabelPosition`, `chartColors` from the palette, quiet axes and grid, `showLegend: false` for one series. Only chart types PowerPoint cannot draw (Sankey, network, chord) go in as images; for trendlines or error bars compute the series or post-process the OOXML.
- Stacked bar or column: `dataLabelPosition` must be `ctr`, `inEnd` or `inBase`; `outEnd` corrupts the file.
- A combo series with `secondaryValAxis`/`secondaryCatAxis` needs both `valAxes` and `catAxes` with two entries each; otherwise undeclared axis ids make PowerPoint discard the chart.
- Never reorder the children of `<p:presentation>`; `notesMasterIdLst` follows `sldIdLst` and moving it makes the deck unopenable.
- Icons: render `react-icons` to SVG, rasterise with `sharp` at 256 px or more, insert with `addImage({ data: "image/png;base64," + buf.toString("base64") })` (prefix required).
- After `writeFile()` run `validate.py`; fix faults in the generator, not in the packed XML.
- With `python-pptx` for generation: define the footer rail and use the cursor pattern in [fidelity-audit](references/fidelity-audit.md); `OverflowError` on a block is a build error, not a nuisance.

## Editing existing decks and templates

```bash
python scripts/office/inspect_package.py deck.pptx              # untrusted input only
python scripts/office/safe_unpack.py deck.pptx unpacked/         # bounded, no symlinks
python scripts/add_slide.py unpacked/ slide2.xml --after slide2.xml   # duplicate a slide or layout
# reorder or delete: edit <p:sldIdLst> in ppt/presentation.xml
python scripts/clean.py unpacked/                                # drop orphaned slides, media, rels
# edit ppt/slides/slideN.xml
(cd unpacked && zip -Xr ../out.pptx .)                           # zip from INSIDE; out.pptx must not exist yet (zip updates an existing archive and keeps stale parts)
python scripts/office/validate.py out.pptx --original deck.pptx
```

- Do all structural work (add, delete, reorder) before editing any slide's content: `add_slide.py` copies verbatim, and `clean.py` deletes any slide missing from `sldIdLst`, including one you just wrote.
- Never copy slide files by hand. `add_slide.py deck.pptx slide2.xml -o out.pptx` works on a file; always pass `-o` or it rewrites the input. A duplicated slide still references the source's chart, SmartArt and embedded parts, so editing one slide's chart changes the other's.
- Legacy `.ppt`: `python scripts/office/soffice.py --headless --convert-to pptx file.ppt`. `.potx` unpacks and packs identically; keep the extension.
- Parse with `defusedxml.minidom`, never `xml.etree` round trips. `xml:space="preserve"` on `<a:t>` with leading or trailing spaces. One `<a:p>` per item.
- `python-pptx` cannot duplicate a slide, loses run formatting through `text_frame.text = ...` (assign `run.text`), and cannot read SVG or EMF images.
- `python scripts/pptx_edit.py` combines in one pass: `--replace-text OLD NEW` (merges identically formatted runs first), `--chart-data` (full replace, or `ops`: `update_series`, `add_series`, `remove_series`, `rename_category`, `set_title`), `--swap-image`, `--duplicate-slide N` (independent copy with remapped relationships; refuses chart slides instead of corrupting them), `--remove-slide`, `--move-slide`, `--set-background`, `--hyperlink`, `--enable-slide-number`, `--set-footer`, `--set-notes`, `--append-notes`. Use `--output` to keep the original. Chart `replace_data` normalises anything beyond categories and numeric series, and chart type cannot change.
- Before any destructive XML edit make a backup copy; if a template mixes in instruction boxes, see [template-filling](references/template-filling.md).

## Design

Do not make boring slides: every slide needs a visual element (image, chart, icon, shape).

- Palette: bold and specific to the topic; one colour dominates (60-70% weight), 1-2 supporting tones, one sharp accent. Dark backgrounds for title and closing, light for content, or commit to dark throughout.
- One motif repeated on every slide (rounded image frames, icons in coloured circles). No accent stripes, header or footer bars, side stripes or underlines under titles.
- Vary layouts: two columns, icon rows, 2x2 or 2x3 grids, half-bleed image, large stat callouts (60-72 pt), comparison columns, timelines.
- Left-align body text; centre only titles. Titles 36-44 pt bold, section headers 20-24, body 14-16, captions 10-12 muted. Margins at least 0.5 inch, 0.3-0.5 inch between blocks, one spacing value consistently.
- Fonts: the file only names a font; the viewer's PowerPoint renders it. Safe, metric-compatible set: Arial, Calibri, Cambria, Times New Roman, Courier New, Bookman Old Style, Century Schoolbook (pair a serif header with a sans body). Georgia, Trebuchet MS, Impact, Arial Black, Garamond, Consolas and Palatino render with different widths in headless QA: leave about 10% slack and do not trust the preview's text fit. Do not default to Aptos.
- No cream or beige defaults; use white or the brand palette. Text must never overflow its shape; shrink, split or enlarge.

## Verification

1. `python scripts/office/validate.py out.pptx` (with `--original` for template-derived decks; structural checks ignore it and report inherited problems too). It names the fix for each failure.
2. `markitdown out.pptx` shows the right text, order and no placeholders.
3. Render:
   ```bash
   python scripts/office/soffice.py --headless --convert-to pdf out.pptx
   mkdir render-new                      # a fresh directory per round, so old images never mix in
   pdftoppm -jpeg -r 150 out.pdf render-new/slide
   ```
   (or `python scripts/pptx_render.py out.pptx --outdir render`, which exits 0 with a `missing` list when tools are absent). View every image fresh: overflow and cut-off text first, then overlaps, collisions with footers, gaps under 0.3 inch, margins under 0.5 inch, misaligned columns, low contrast, orphaned decoration after text replacement, leftover placeholders. Delegate this inspection to the `office-visual-qa` agent when it is available. A blank render is a renderer failure: stop and say the visual check is unavailable.
4. Scripted builds: `python scripts/verify_layout.py out.pptx` reports 0 violations (no content below the footer rail, nothing off the canvas).
5. Tests: `python -m unittest discover -s tests` (needs `python-pptx`).

## Pitfalls

- Hex colours with `#` or alpha digits, negative shadow offsets, `outEnd` on stacked charts, incomplete secondary axes: files PowerPoint refuses to open.
- Duplicating after editing content, or running `clean.py` before `sldIdLst` is final.
- Rewriting the input deck in place by forgetting `-o` or `--output`.
- A deck with a title placeholder replaced by a text box loses navigation and accessibility.
- Treating a headless render as proof of how PowerPoint draws it.
- Changing a label without changing the chart's series data.

## References

- [template-filling](references/template-filling.md): placeholder kinds, inventory/replace flow, quality gates, spec-first production.
- [number-refresh](references/number-refresh.md): approval-gated update of figures across a deck.
- [data-binding](references/data-binding.md): reading figures from a workbook with source footnotes.
- [fidelity-audit](references/fidelity-audit.md): geometry audit, rails, cursor flow, font discipline.
- [print-and-posters](references/print-and-posters.md): untrusted decks, effective DPI, contrast, alt text.
