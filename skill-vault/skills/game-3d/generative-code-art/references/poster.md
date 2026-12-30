# Art poster (path B): PNG and PDF from Python

A single-page (or multi-page) art object drawn with Python and Pillow: museum or magazine quality, 90% visual, 10% essential text. Start from `templates/poster.py`; the helpers live in `scripts/poster_kit.py`.

## Contents

- [Flow](#flow)
- [Canvas sizes](#canvas-sizes)
- [Visual language](#visual-language)
- [poster_kit API](#poster_kit-api)
- [Layout check](#layout-check)
- [Refinement pass](#refinement-pass)
- [Multi-page](#multi-page)
- [Notes on PDF](#notes-on-pdf)

## Flow

1. Visual manifesto (manifesto.md): name, 4-6 paragraphs on space, form, color, scale, rhythm, hierarchy; keep it generic so it could serve other pieces.
2. Conceptual seed: the request's subject as a quiet reference in counts, ratios, palette or structure.
3. Plan: size and dpi, margin, grid, palette (2-5 colors), fonts (2-3 roles), the one dominant gesture.
4. Draw: copy `templates/poster.py`, replace `draw()`. Everything random comes from `p.rng` (seeded).
5. Run: `python3 my_poster.py --out out/plate --seed 7 --debug`. The layout check must report 0 problems (exit 0).
6. Refine (second pass, no new elements). Re-run the check.
7. Deliver PNG and/or PDF plus the manifesto, seed and command.

## Canvas sizes

| Format | Pixels at 300 dpi | Ratio |
|---|---|---|
| A4 portrait | 2480 x 3508 | 1 : 1.414 |
| A3 portrait | 3508 x 4961 | 1 : 1.414 |
| A2 portrait | 4961 x 7016 | 1 : 1.414 |
| 12 x 16 in | 3600 x 4800 | 3 : 4 |
| 18 x 24 in | 5400 x 7200 | 3 : 4 |
| square print 12 in | 3600 x 3600 | 1 : 1 |
| screen poster | 2160 x 2700 | 4 : 5 |

Margin: at least 6% of the short side (the default); 8-12% feels calmer. Work at the final pixel size; do not upscale afterwards.

## Visual language

The dependable default for code-drawn art posters is the language of systematic observation applied to something intangible:

- dense accumulation of marks, repeated elements, layered patterns that build meaning through patient repetition and reward a long look;
- perfect shapes and repeating structures (grids, strata, orbits, contour lines, glyph fields);
- sparse, clinical typography and reference markers (plate numbers, indices, scale bars, coordinates, a seed) that suggest a diagram from an imaginary discipline;
- one or two phrases placed quietly, anchoring the piece;
- a limited palette that feels chosen: paper-toned ground, one ink family, one accent used sparingly.

Context may change the volume: a loud subject can take one large, heavy word (`Boldonse-Regular`, `BigShoulders-Bold`), a quiet one only whispered labels. Even for a game, film or book subject, keep it art, never cartoonish or amateur.

Type rules are in typography.md: at most 2-3 fonts with distinct roles, mostly thin, nothing outside the margin, nothing overlapping.

## poster_kit API

```python
from poster_kit import Poster, load_font, list_fonts
p = Poster(width, height, margin=None, bg="#f2efe8", dpi=300, seed=0, mode="RGB")
p.left, p.top, p.right, p.bottom          # margin box
p.rng                                     # random.Random(seed): use it for every random choice
p.font("Jura-Light", 48)                  # bundled stem or a path to a .ttf/.otf
p.text((x, y), "label", font, fill="#222", anchor="la", tracking=0, spacing=None, align="left", name=None, collide=True)
p.rect(box, fill=None, outline=None, width=1, collide=False)
p.ellipse(box, ...); p.line(points, fill, width); p.polygon(points, ...)   # collide=False by default
p.mark(bbox, name="field", collide=True)  # register a region you drew with p.draw / numpy / anything
p.grid(cols, rows, gutter=0, box=None)    # cell boxes inside the margin box (or a given box)
p.check(gap=0) -> [problems]; p.report(gap) -> exit code; p.debug_overlay("debug.png")
p.new_page(bg) -> problems of the finished page; p.save_png(path); p.save_pdf(path)
```

Anchors follow Pillow: first letter horizontal (`l`, `m`, `r`), second vertical (`a` ascender, `t` top, `m` middle, `s` baseline, `b` bottom, `d` descender). Bottom-left caption: `anchor="ld"` at `(p.left, p.bottom)`. `p.draw` is the raw `ImageDraw` for anything the helpers do not cover; register such regions with `p.mark()` when labels must keep clear of them.

## Layout check

`check(gap)` reports:

- `off-canvas`: any element (collidable or not) leaving the canvas;
- `outside margin`: a collidable element (text by default, marks, shapes drawn with `collide=True`) crossing the margin;
- `overlap`: two collidable elements overlapping or closer than `gap` px.

Fields, textures and repeated marks are drawn with `collide=False` so they may overlap each other; register the whole field with `p.mark()` so labels keep clear of it. Use `--debug` (`debug_overlay`) to see boxes: red collidable, grey free, blue margin. Text boxes are measured from the rendered glyphs, so italic overhang and descenders are included.

## Refinement pass

Treat the first render as not yet good enough. In the second pass do not add graphics, filters or new fonts. For each element ask: how can what is already here become more of a piece?

- Tighten spacing to a consistent rhythm (multiples of one unit); align edges to the grid.
- Reduce stroke weights or contrast where noise competes with the dominant gesture; strengthen the gesture itself.
- Recalibrate the palette: neutrals derived from the dominant hue, accent under about 10% of the area.
- Shorten text; check tracking, size steps and optical alignment of captions.
- Re-run the check; view at 100% and at thumbnail size.

## Multi-page

When more pages are requested, each page is a distinct variation on the same philosophy (a different plate of the same imaginary study), together telling a quiet story. `p.new_page()` closes the current page (returns its problems) and starts a fresh one; `p.save_pdf()` writes all pages into one PDF. Separate PNGs: call `p.save_png(f"plate-{i}.png")` before each `new_page()`.

## Notes on PDF

Pillow writes a raster PDF (each page is an image at `dpi`): fine for print at 300 dpi and for screen. Vector PDF (crisp type at any zoom) is optional and needs another library such as reportlab or pycairo; only use it if it is already installed or the user agrees to install it. Embed fonts from `fonts/` in that case and keep the OFL files with the output if fonts are shipped.
