# SVG marks and icons

Write simple marks and icons directly as SVG: exact, editable, tiny, and free. When a project already has an SVG, logo or icon system, extend it in code; do not generate a bitmap for it.

## Contents

- [Icon rules](#icon-rules)
- [Mark rules](#mark-rules)
- [Icon styles](#icon-styles)
- [Icon categories](#icon-categories)
- [Templates](#templates)
- [Checks](#checks)

## Icon rules

- `viewBox="0 0 24 24"` (standard) or `0 0 16 16` (compact); keep one viewBox across the set.
- Colors through `currentColor` so CSS controls them; no hardcoded colors in UI icons.
- A `<title>` with a short description (accessibility); decorative uses can still set `aria-hidden` in the markup.
- No `<text>`, embedded fonts, raster `<image>`, external references, `<script>`, `<foreignObject>` or event attributes.
- Minimal path nodes; integer or half-pixel coordinates on the grid to stay crisp.
- Design at 24 px, test at 16 px and 48 px. Strokes thinner than about 1 px at the smallest size disappear (stroke 1.5 on a 24 grid is 1 px at 16 px).
- Outlined styles: `fill="none"`, one stroke width for the whole set, `stroke-linecap="round"` and `stroke-linejoin="round"` (or square caps and miter joins for a sharp style, consistently).
- Keep about 2 px padding inside the 24 grid so optical sizes match.

## Mark rules

- A square artboard with an even grid (for example `viewBox="0 0 96 96"`), the mark centered with clear space.
- Filled shapes rather than strokes for the final mark, so every tool renders the same weight; keep strokes only for line-art styles and outline them before handoff if the target tool needs it.
- At most two subject colors plus background by default (`--max-colors 3`); also deliver single-color black and reversed versions.
- Build from primitives (`circle`, `rect` with `rx`, simple `path` arcs); express the idea with one cut, fold or negative-space move (`fill-rule="evenodd"` or a `<mask>`).
- Wordmarks: set the name in a licensed typeface, adjust spacing, then outline the text to paths for delivery; no live `<text>` in delivered files.
- Name files by role: `mark.svg`, `mark-mono-black.svg`, `mark-reversed.svg`, `lockup-horizontal.svg`, `lockup-stacked.svg`, `symbol.svg`.

## Icon styles

| Style | Stroke | Fill | Fits |
|---|---|---|---|
| outlined | 2 px | none | UI, web apps, dashboards |
| filled | 0 | solid | mobile nav bars, toolbars |
| duotone | 0 | primary + secondary at 30% opacity | marketing, feature sections |
| thin | 1-1.5 px | none | editorial, minimal UI |
| bold | 3 px | none | headers, emphasis |
| rounded | 2 px, round caps and joins | none | friendly apps |
| sharp | 2 px, square caps, miter joins | none | enterprise, fintech |
| flat | 0 | solid, no gradient or shadow | material-style UI |
| gradient | 0 | linear or radial | modern marketing |
| glass | 1 px | semi-transparent | overlays, cards |
| pixel | 0 | solid on a pixel grid | retro, games |
| hand-drawn | varies | none | casual, creative |
| isometric | 1-2 px | partial | docs, diagrams |
| glyph | 0 | single solid shape | system UI, compact |
| animated-ready | 2 px | varies, named groups and ids | interactive UI |

## Icon categories

Use for naming and for search terms: navigation (arrows, menu, home, chevrons), action (edit, delete, save, download, upload, share, copy, search), communication (mail, chat, phone, bell), media (play, pause, volume, camera, image), file (document, folder, archive, cloud), user (person, group, settings, lock, key, shield), commerce (cart, bag, wallet, card, receipt, tag), data (chart, graph, table, filter, calendar), development (code, terminal, bug, branch, server), social (heart, star, bookmark, flag, trophy), weather (sun, moon, cloud, rain), map (pin, compass, globe, route).

## Templates

Outlined UI icon:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"
     fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <title>Upload</title>
  <path d="M12 16V4"/>
  <path d="M7 9l5-5 5 5"/>
  <path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>
</svg>
```

Two-color mark with a negative-space cut:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="96" height="96">
  <title>Acme mark</title>
  <rect width="96" height="96" rx="20" fill="#F4EFE6"/>
  <path fill="#1F4E79" fill-rule="evenodd"
        d="M48 14a34 34 0 1 1 0 68a34 34 0 0 1 0-68zm0 18a16 16 0 1 0 0 32a16 16 0 0 0 0-32z"/>
  <path fill="#E07A5F" d="M48 32h22v16H48z"/>
</svg>
```

When a model writes SVG text directly, give it the same rules: output only valid SVG, the viewBox, `currentColor` (icons), a `<title>`, no text, fonts, raster images or external references, minimal nodes, and the style line from the table. Then run the check below; models often emit stray `<text>`, mixed stroke widths or off-grid coordinates.

## Checks

`scripts/svg_check.py` validates files and sets:

| Check | Level |
|---|---|
| Parses as XML with an `<svg>` root | FAIL |
| `viewBox` present | FAIL |
| `<script>`, `<foreignObject>`, `on*` event attributes, external or raster references | FAIL |
| `<text>` present (unless `--allow-text`) | FAIL |
| `<title>` missing | FAIL for icons, WARN for marks |
| Hardcoded colors in icon mode (use `currentColor`) | WARN |
| Distinct colors above `--max-colors` in mark mode | FAIL |
| Drawable shapes above `--max-shapes` in mark mode | WARN |
| Stroke thinner than 1 px at `--min-size` | WARN |
| Non-square viewBox in icon mode | WARN |
| Set level: mixed viewBoxes or stroke widths across files | WARN |
| File larger than 10 KB | WARN |

```bash
python3 scripts/svg_check.py brand/icons/*.svg --mode icon --min-size 16
python3 scripts/svg_check.py brand/logo/mark.svg --mode mark --max-colors 3 --max-shapes 7
```
