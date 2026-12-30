# Export: diagram HTML to SVG and PNG

Turn a generated diagram HTML file into a portable `.svg` and/or `.png` next to it. **Manual only:** never export unprompted, and never add export files as a side effect of drawing.

## Scope

Both formats are **diagram-only**: just the `<svg>` node. Editorial wrappers (header, summary cards, footer of a full variant) are dropped by design; the deliverable is the figure itself for slides, documents, vector editors or social cards. If the user wants the cards in the picture, that is a full-page screenshot from their browser or a PDF print, not an export.

`<skill>` below is this skill's folder.

## Defaults and flags

| Request | Output |
|---|---|
| No format given | `.svg` and `.png` |
| `--format=svg` | `.svg` only; no browser needed |
| `--format=png` | `.png` only |
| `--scale=1`, `2` (default) or `3` | PNG device scale factor; anything else is refused |
| `--output=<base>` | `<base>.svg`, `<base>.png` (extension appended per format) |
| `--registry` alone | **only** `<base>.registry.json`; no image, no browser check ([export-registry.md](export-registry.md)) |
| `--registry` plus `--format` | registry JSON plus the requested image formats |

## Refuse before writing anything

- No source path: ask which `.html` file. Do not guess.
- No `<svg>` block: the file is not a diagram; say so.
- A gallery or multi-diagram page (more than one `<svg role="img">`, such as an `assets/index.html` gallery): ask which specific diagram file.
- PNG requested with a scale outside 1 to 3: reject.
- SVG export (or PNG `--width`) of an `<svg>` without a `viewBox`: refuse to guess; fix the source.

## SVG export

```bash
python3 <skill>/scripts/export_svg.py diagram.html [out.svg] [--no-font-import]
```

The helper is the source of truth for the transform; reimplement it only if the script is unavailable, and then keep the behaviour identical:

1. Extract the **first top-level** `<svg>...</svg>` block, counting nesting so inline icon `<svg>` elements inside the diagram stay with it.
2. Make it standalone: add `xmlns="http://www.w3.org/2000/svg"` if missing; require a `viewBox`; keep `role="img"`, `aria-labelledby` and the first-child `<title>`/`<desc>` exactly as authored; drop HTML comments (authoring notes, and `--` inside a comment is invalid XML); rewrite HTML-only attribute syntax as XML (a valueless `data-motion-item` becomes `data-motion-item=""`, unquoted values get quotes; CDATA untouched); set `id="<slug>-root"` on the `<svg>`, where `<slug>` is the source basename.
3. **Carry the page CSS into the SVG.** Class-styled diagrams declare fills and type in the page `<style>`; a bare fragment renders as black boxes. Strip CSS comments; reduce at-rules to the default screen state of a static figure (remove `@import` and `@charset`; unwrap `@supports` and `@media (prefers-reduced-motion: reduce)`; drop print, dark-scheme, breakpoint, `@keyframes` and `@font-face` blocks so no conditional rule applies unconditionally); re-scope `:root` custom properties onto `#<slug>-root`; turn selectors that start at the svg element (`svg .zone`, `svg text`) into `#<slug>-root .zone`; prefix every other kept selector with `#<slug>-root `; drop page chrome (`*`, `html`, `body`, `main`, headings, `p`, frame, eyebrow, summary, card, header, footer, the `.diagram-container` scroller and the bare `svg { min-width }` layout rule); carry `color` and `font-family` from the dropped `body` rule onto the root, because `currentColor` and unstyled text inherit them; XML-escape `&` and `<` in the carried CSS.
4. Insert one `<style>` at the top of `<defs>` with the web-font `@import` (ampersands written as `&amp;`, since a standalone SVG is strict XML) and the scoped rules. `--no-font-import` omits the import for offline or private hand-offs; viewers then fall back to system fonts.
5. **Namespace `<defs>` IDs.** Prefix every `marker`, `pattern`, gradient, `filter`, `clipPath`, `mask` and `symbol` ID with `<slug>-` and rewrite `url(#...)`, `href="#..."` and `xlink:href="#..."`, longest ID first, so a light figure inlined next to its dark twin does not borrow its arrowheads.
6. Normalize `fill`/`stroke` presentation attributes for strict SVG 1.1 importers: `rgba(r,g,b,a)` becomes `#rrggbb` plus `fill-opacity`/`stroke-opacity`, and `transparent` becomes `none`. Some slide-software importers paint `rgba(...)` and `transparent` as opaque black. Custom properties inside the `<style>` block stay as they are.
7. **Gate:** if the result still uses `class=` but carries no diagram CSS rules (a fonts-only style does not count), stop and fix the carry step.
8. Prepend the XML declaration, check the document parses as XML, and write `<basename>.svg` next to the source unless an output path was given.

Tell the user: tools that do not fetch remote fonts at import time (some vector editors, older viewers) substitute typography. Any modern browser renders the SVG correctly; for pixel-exact portability recommend the PNG.

## PNG export

```bash
python3 <skill>/scripts/export_png.py diagram.html [out.png] [--scale 1|2|3 | --width PX]
python3 <skill>/scripts/export_png.py --check-browser
```

The script renders **the original HTML** (font loading is already wired there), not the extracted SVG, and screenshots only the first `<svg>` element's box with a **transparent background**, so it sits on any slide or page color without a halo.

- **Dependency:** it needs the Playwright Python package and a Chromium build, importable by the `python3` you run (if `python3 -c "import playwright"` fails, try `python`, the usual name on Windows, and use whichever passes). If they are missing it prints the install instruction and exits 3. Show that message and stop. **Never install anything automatically**; the user asked for one export, not a system change.
- **Stalled fonts:** the page loads with `domcontentloaded`, then waits up to 15 s for `networkidle`. On a timeout (a webfont request stalled behind a proxy) the script cancels the load with `window.stop()`, captures with fallback typography and prints a warning to stderr; pass that warning on to the user. Any other error fails the export normally.
- **Overflow release:** `min-width` equals the viewBox width, so a 1280-wide SVG inside a 1200px frame is clipped on screen by its scroller. The script sets `overflow: visible` on every ancestor before capture; without it the PNG keeps its full size but a blank right edge.
- **Motion pages:** when the HTML has a `data-motion-root`, the script loads `?motion=static`, waits for `document.fonts.ready`, and captures only if the root reports `data-frame="static"`. Never capture after an arbitrary delay.
- Exit codes: 0 ok, 2 invalid input, 3 missing dependency, 4 render failure.

## Sizing the PNG

Pixel size is the SVG `viewBox` times the device scale factor, so the size decision was made when the diagram was drawn ([output-spec.md](output-spec.md) section 2). Export only picks the multiplier.

| Destination | Scale | From a 1280x720 viewBox |
|---|---|---|
| Docs, README, wiki | 2 | 2560x1440 |
| Projected slide deck | 2 | 2560x1440 |
| Print, PDF handout | 3 | 3840x2160 |
| Inline thumbnail, email | 1 | 1280x720 |

For an exact pixel width (a 1200px link card, a 1920px slide image) use `--width`; the script computes `scale = width / viewBox width` and accepts it only between 1 and 4:

- Below 1 soft-focuses the type: redraw at a smaller preset instead.
- Above 4 upscales a layout designed for a smaller canvas: redraw at a slide or print preset.
- If the target aspect ratio differs from the viewBox, say so and offer to redraw at the matching preset. Padding or cropping a finished diagram breaks the 40px safe margin.

## Report

After export, report each output path with its size (bytes, and pixel dimensions for PNG), plus the scale used. The scripts print these lines.

## Never

- Modify the source HTML.
- Add export buttons or `<script>` tags. Static diagrams stay script-free; a motion-enabled source keeps its own scoped controller and export never injects another.
- Embed the HTML wrapper into the SVG through `foreignObject`.
- Auto-emit `.svg`, `.png` or `.registry.json` alongside drawing.
