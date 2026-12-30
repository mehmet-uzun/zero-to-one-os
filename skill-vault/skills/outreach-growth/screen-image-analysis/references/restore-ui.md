# Restoring a UI from a reference image

Use when turning a screenshot or design image into a page or component in HTML/CSS or the project's own frontend stack, or checking an implementation against its reference (enter at "Verify and converge"). For isolated icons and logos read `restore-graphic.md`.

## Choose the mode

- **Fast mode** when the user wants a rough, quick or first-pass result: preserve hierarchy, major regions, visible text and the primary state; approximate spacing, exact colors, shadows and icon geometry. At most six inspection rounds of image looks; no tracing, no repeated color sampling, no iterative diffing. Render once, fix one structural failure, deliver.
- **Standard mode** when the user wants close, precise or production-ready alignment.

## Standard workflow

1. **Preserve the reference** (durable copy) and inspect the target project first: stack, component library, fonts, icons, assets, design tokens.
2. **Coordinate system.** Record the reference size and the target viewport. Screenshots may be high-DPI: derive the ratio from the actual sizes, never assume 2x.
3. **Inventory outside-in.** Whole image first for layout, then each dense block cropped (`scripts/crop.py`) for text, component type and state. Boxes you estimate are handles, not measured boundaries.
4. **Classify each element** as reuse an existing component or asset, code-native (text, inputs, buttons, cards, tabs, layout, simple shapes), screenshot-backed (proprietary logos, illustrations, textures, no source asset) or hybrid. Never flatten text or controls into a bitmap; never redraw extractable brand artwork.
5. **Extract screenshot-backed visuals** with a tight region (`scripts/extract_fg.py`), inspect the result on light and dark backgrounds.
6. **Build the native frame** with the project's components. Take colors from `scripts/dominant_colors.py`, not from prose. Match structure and proportions before small spacing.

## Verify and converge by impact

1. Render at the same logical viewport (`screen-capture`: `html_shot.py`, with `--full-page` for a long reference rather than a taller viewport, which changes `vh` layout).
2. Compare render and reference at the same dimensions, side by side, and locate hard-to-see differences with `scripts/pixel_diff.py`.
3. Fix material differences first: missing or wrong content, hierarchy, wrapping, alignment, scale, component state, distorted assets, clearly different primary colors.
4. Re-render after each meaningful fix. Stop when only font rasterization, antialiasing and subpixel placement remain.

## Boundaries

- Do not ship a screenshot of the page as the implementation, and do not use bitmaps for text or controls that must stay selectable, accessible, interactive, localized or responsive.
- Do not stretch an extracted bitmap beyond the resolution of the reference; obtain a source asset or rebuild a vector.
- The pixel-diff percentage is a locator, not the acceptance target.
- Always compare with the original reference.
