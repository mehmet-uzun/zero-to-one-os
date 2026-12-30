---
name: logo-icon-identity
description: "Logo concepts, mascot mark, SVG icon set, app icon and favicon size exports, brand kit board and identity mockups. Logo tasarla, maskot, marka işareti, ikon seti, uygulama ikonu, favicon boyutları, marka kimlik panosu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Logo, icon and identity

Design marks that survive reduction: logo concepts from a category and core metaphor, mascot marks under a measurable complexity budget, SVG icon sets that match what already exists, platform icon and favicon exports, and brand boards built from an approved mark.

## When to use

- A new logo, symbol, lettermark, monogram or wordmark, or a refresh of one.
- A mascot or character mark that must read at 32 x 32.
- UI icons: a new set, missing icons for an existing set, or replacing placeholders.
- App icon, favicon, PWA and store icon size sets, or 1x/2x/3x density sets from one master.
- A brand guidelines board (3 x 3 or 2 x 3 panels) or identity mockups (stationery, signage, merch) from an approved mark.

## When not to use

- Banners, covers, social posts, share images and thumbnails with copy: `banner-social-graphics`.
- Photos, illustrations, textures or one-off bitmap edits: `image-generate-edit`. Product listing sets: `product-image-set`.
- Picking a UI palette, font pairing or design tokens for a site: the frontend design-system method.
- Brand voice and messaging copy. Trademark clearance (needs a professional search).

## Requirements

- Nothing mandatory: marks and icons are written as SVG code; the open icon search uses a keyless public API.
- Optional image backend through `image-generate-edit` (mascot candidates, board atmosphere panels, mockup photos). Paid APIs only with the user's approval and a cost ceiling.
- Optional `python3` scripts in `scripts/`: `svg_check.py` (standard library), `icon_fetch.py` (standard library, network), `export_sizes.py` (Pillow: `python3 -m pip install Pillow`; for SVG input also one rasterizer: `rsvg-convert`, `resvg`, `cairosvg`, `inkscape`, ImageMagick `magick`, or macOS `sips`).
- Optional: `iconutil` (macOS) to turn an `.iconset` into `.icns`; a platform symbol library where the target platform has one.

## Steps

1. **Inventory before designing.** Search the project for an existing mark or icon system (`*.svg`, `icons/`, `assets/`, design tokens, app manifests, favicons). If one exists and the task extends it, edit it as code: do not generate bitmaps for it. Measure what exists: viewBox, stroke width, fill or stroke style, corner and cap style, color tokens, pixel sizes (`python3 scripts/svg_check.py icons/*.svg` reports viewBoxes and stroke widths).

2. **Read context, ask once.** Infer product purpose, audience and personality from the README, docs, landing copy, manifests and tokens. If that is not enough, ask one consolidated round: what it does, who it serves, how it should feel. Get the exact brand name spelling. Do not run a long branding workshop unless asked.

3. **Write the brief** with [references/concept-methods.md](references/concept-methods.md): category, audience, emotional promise, core metaphor, what to avoid, mark type (wordmark, lettermark, pictorial, abstract, mascot, emblem, combination), at most two concept methods, palette (two subject colors plus one background by default).

4. **Propose three directions**, one line each: `<subject or metaphor> — <product connection> — <defining silhouette>`. If the user named a subject, keep it and vary treatment (silhouette, secondary color region, defining feature, personality). Propose a candidate count (default six: two per direction) and wait for approval, unless the request already authorizes a batch.

5. **Produce candidates by type:**
   - **Geometric symbol, lettermark, monogram, icon:** write SVG directly following [references/svg-marks.md](references/svg-marks.md).
   - **Wordmark:** set the name in a licensed typeface, adjust spacing, then convert text to outlined paths for delivery; record the font and its license.
   - **Mascot or illustrative mark:** generate through `image-generate-edit`, one call per candidate (spawn `image-generation-worker` per candidate for large batches), using the pictorial prompt skeleton and complexity budget in [references/mark-prompts.md](references/mark-prompts.md). Never tell the generator the image is a logo or icon. Distribute candidates across lower-left and lower-right and label them `A1, A2, B1...`. Deliver every result as-is: no hidden filtering, no automatic retries, no retouching.
   - **Icon set:** search open-source libraries first ([references/icon-sources.md](references/icon-sources.md)): `python3 scripts/icon_fetch.py search "upload" --prefix lucide`. Use one collection per set, record each icon's license, and draw only the icons the library lacks, matching its grid and stroke.

6. **Check every SVG** and fix all FAIL lines:

   ```bash
   python3 scripts/svg_check.py brand/logo/*.svg --mode mark --max-colors 3
   python3 scripts/svg_check.py brand/icons/*.svg --mode icon
   ```

7. **Test reduction.** Render a legibility sheet and look at it: the mark must read at 32 px (favicon at 16 px), in one color, and in black and white.

   ```bash
   python3 scripts/export_sizes.py legibility --src brand/logo/mark.svg --out brand/review/
   ```

8. **Present** all candidates together: label, direction and rationale, assigned corner (generated) or construction note (SVG), file path, dimensions, prompt and color mapping. The user picks; refinements happen only on request.

9. **Finalize the approved mark:** redraw a generated mascot as clean SVG paths (the bitmap is the concept, not the deliverable), then build variants: horizontal, stacked, symbol only, single-color black, single-color reversed. Define clear space (for example the height of one named element) and a minimum size.

10. **Export platform sizes** from the final SVG or a 1024 px master ([references/export-sizes.md](references/export-sizes.md)):

    ```bash
    python3 scripts/export_sizes.py favicon --src brand/logo/symbol.svg --out brand/exports/web
    python3 scripts/export_sizes.py app-icon --src brand/logo/symbol.svg --bg "#0F766E" --out brand/exports/app
    python3 scripts/export_sizes.py density --src brand/icons/upload.svg --name upload --base 24 --out brand/exports/icons
    ```

11. **Board and mockups (optional)** from the approved mark with [references/brand-board.md](references/brand-board.md). Compose boards in HTML/CSS with the real SVG so the mark is never redrawn; use generation only for atmosphere panels and mockup photos, always attaching the final mark as `Image 1: approved mark (reproduce exactly)` and checking that it was not altered.

12. **Deliver** a folder such as `brand/` with `logo/` (SVG variants), `icons/`, `exports/`, `board/` and a `README.md`: colors (hex), typefaces and licenses, clear space, minimum size, do and don't examples, icon sources and licenses. State that originality was checked by eye only and trademark clearance is a separate professional step.

## Verification

- `svg_check.py` reports 0 FAIL for every delivered SVG; remaining WARN lines are explained.
- The legibility sheet was viewed: the mark reads at 32 px and in a single color; the favicon reads at 16 px.
- `export_sizes.py` printed every exported file with its pixel size; app store masters have no transparency where the platform forbids it.
- Every candidate is in the report with its label, rationale and prompt or construction note; none was silently dropped.
- Icon licenses are recorded per collection; drawn icons share the set's viewBox and stroke width.
- Script self-test: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

| Pitfall | Instead |
|---|---|
| Generating a bitmap to extend an existing SVG icon set | Edit the vectors; match grid, stroke and caps |
| "Logo" or "icon" in the generation prompt (badges, cards, mockup frames appear) | Describe the picture only |
| One call for a grid of variants (small, inconsistent marks) | One full-size candidate per call |
| Detail creep: outlines, textures, extra colors, scenery | 4-7 large shapes, one defining feature, three semantic colors |
| Sharp tips and thin lines that vanish at small sizes | Blunt rounded ends, thick contours; test at 32 and 16 px |
| Quietly discarding or retouching "bad" candidates | Deliver all, labeled; regenerate only on request |
| Mixing icon collections in one set | One collection, or redraw to its grid and stroke |
| Wordmark shipped as live text in a font the user lacks | Outline the text; record the font license |
| Generated board redraws the logo differently on each panel | HTML board with the real SVG |
| Tiny fake text on boards and mockups | Very little text, large enough to render |
| Copying a famous mark's construction | Reduce from the brand's own metaphor; check resemblance |

## References

- [references/concept-methods.md](references/concept-methods.md): brand strategy questions, five concept methods, category-to-symbol table, mark types, style and color guides, scalability checklist.
- [references/mark-prompts.md](references/mark-prompts.md): pictorial-only rule, complexity budget, shape and color rules, mascot and symbol prompt skeletons, candidate distribution and delivery.
- [references/svg-marks.md](references/svg-marks.md): SVG rules for marks and icons, icon style table, construction tips, `svg_check.py` checks.
- [references/icon-sources.md](references/icon-sources.md): keyless open icon search, matching an existing set, license recording, platform symbols.
- [references/export-sizes.md](references/export-sizes.md): favicon, PWA, iOS, Android, macOS and density size tables; `export_sizes.py` presets.
- [references/brand-board.md](references/brand-board.md): board layouts and panel systems, visual modes, text and color discipline, identity deliverables and mockup prompts.
