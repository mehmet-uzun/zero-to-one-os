# Icon sources and matching an existing set

Search open-source icon libraries before drawing or generating anything. One consistent collection beats a set assembled from many.

## Contents

- [Match what exists first](#match-what-exists-first)
- [Keyless open icon search](#keyless-open-icon-search)
- [Popular collections](#popular-collections)
- [Licenses](#licenses)
- [Platform symbols](#platform-symbols)
- [Drawing the missing ones](#drawing-the-missing-ones)

## Match what exists first

Before adding icons to a project, measure its current icons and copy their parameters:

| Property | How to read it |
|---|---|
| Grid and size | `viewBox` in the SVG; PNG size with `python3 -c "from PIL import Image; print(Image.open('x@2x.png').size)"` or `sips -g pixelWidth -g pixelHeight x@2x.png` (macOS) |
| Stroke or fill | `fill="none"` plus `stroke` means outlined |
| Weight | `stroke-width`; `python3 scripts/svg_check.py icons/*.svg --mode icon` lists distinct stroke widths across the set |
| Caps and joins | `stroke-linecap`, `stroke-linejoin` (round versus square or miter) |
| Corner radius | `rx` on rects, arc radii in paths |
| Color | `currentColor` or design tokens; never invent a new color for one icon |
| Source collection | Comments, file names or a package dependency often name it |

Anti-patterns: generating icons without checking the existing style, default colors when the project has a palette, wrong sizes, committing icons without looking at the rendered result.

## Keyless open icon search

A public icon API aggregates 200+ open-source collections (275,000+ icons) and needs no key. `scripts/icon_fetch.py` wraps it with the standard library:

```bash
# Search all collections, or one collection
python3 scripts/icon_fetch.py search "receipt"
python3 scripts/icon_fetch.py search "upload" --prefix lucide --limit 10

# Collection details including license
python3 scripts/icon_fetch.py collections --prefix lucide,tabler,ph

# Download one icon as SVG (keeps currentColor unless --color is given) and write a license sidecar
python3 scripts/icon_fetch.py fetch lucide:upload --out brand/icons/upload.svg
python3 scripts/icon_fetch.py fetch mdi:receipt-text-outline --out brand/icons/receipt.svg --color 0F766E --height 24
```

`fetch` writes `<file>.license.json` with the icon id, collection name, license title, SPDX id and license URL. Icon ids are `<collection>:<icon-name>`. Set `ICONIFY_API` to use a self-hosted instance of the same API.

Then convert to platform sets with `scripts/export_sizes.py density` ([export-sizes.md](export-sizes.md)).

## Popular collections

| Prefix | Style | Notes |
|---|---|---|
| `lucide` | clean outlined, 24 grid, 2 px stroke | good default for web UI |
| `tabler` | consistent outlined stroke | large set |
| `ph` | six weights per icon (thin to fill, duotone) | pick one weight per set |
| `mdi` | filled and outline variants | very large set |
| `ri` | filled and line variants | |
| `solar` | bold, linear, outline variants | |
| `carbon` | enterprise design language | |
| `heroicons` | outline and solid, 24 and 20 grids | |

Browse visually at the collection gallery the same API powers (icon-sets.iconify.design).

## Licenses

- Record the license per collection (the `fetch` sidecar does this) and list it in the deliverable README.
- MIT, ISC and Apache-2.0 collections are permissive; keep the copyright notice where the license requires it.
- Some collections are CC BY (attribution required) or have custom terms. Check the sidecar before shipping and add attribution where required.
- Do not mix in icons copied from product UIs or paid packs without a license.

## Platform symbols

Some platforms ship a native symbol library (for example the system symbol set on macOS and iOS). Use it when the app should look native on that platform; it works only inside that platform's tooling and license terms. Match weight and scale to the system UI, and fall back to an open collection for cross-platform builds.

## Drawing the missing ones

When no collection has the needed concept:

1. Copy the grid, stroke width, caps, joins, corner radius and padding of the chosen collection.
2. Draw from primitives on that grid ([svg-marks.md](svg-marks.md)); reuse sub-shapes from sibling icons (the same arrowhead, the same document corner).
3. Run `svg_check.py --mode icon` over the whole set, not only the new file, so mixed stroke widths show up.
4. View the new icon next to three existing ones at 16 and 24 px.
