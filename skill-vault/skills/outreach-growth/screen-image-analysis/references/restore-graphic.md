# Extracting or rebuilding a graphic asset

Use when the deliverable is an isolated icon, logo or illustration as transparent PNG or SVG. For a whole page read `restore-ui.md` and use this only for the visuals it identifies.

## Least destructive first

1. Reuse the original source asset if the project has it.
2. Extract a transparent PNG when the visual only needs the captured size (default for screenshot-only brand artwork).
3. Trace an irregular, flat, high-contrast shape when SVG is required.
4. Hand-write simple editable geometry or stroke icons, using the trace or pixel measurements as evidence.

## Extract a transparent PNG

The final region must be tight around the ink: a loose crop that touches neighbouring text or borders keeps those pixels as foreground.

```bash
python3 scripts/extract_fg.py shot.png --region X1,Y1,X2,Y2 -o asset.png
python3 scripts/extract_fg.py shot.png --region X1,Y1,X2,Y2 --mode dark -o asset.png   # gray or black line art
python3 scripts/crop.py shot.png --region X1,Y1,X2,Y2 --scale 4 -o work/asset4x.png      # small icon, then auto mode
python3 scripts/extract_fg.py work/asset4x.png
```

Use `--exclude-color '#RRGGBB'` when a connected background color would be kept. If auto centering is wrong give a tighter region or a measured `--boxes` value instead of widening the crop. Inspect the result on light and dark backgrounds: complete ink, clean alpha edges, no neighbouring fragments.

## Rebuild an SVG only when the deliverable needs one

```bash
python3 scripts/trace.py asset.png -o asset.svg
python3 scripts/trace.py asset.png --polygon -o asset.svg
```

Ship traced paths for organic shapes. For rectangles, circles and pills use the trace as a measurement and write the simple SVG. A small stroke icon is usually a hand-written centerline path (`stroke`, `fill="none"`): trace outlines both sides of the raster stroke, so use `--polygon` to recover endpoints, corners and stroke width.

When reusing traced paths: composite transparent output on the intended background before judging it; copy each path's `transform` together with its `d`; keep opposite-winding subpaths together so holes stay holes.

## Verify

Render the asset at its delivery size and compare with the same tight box of the reference (overlay or `pixel_diff.py`) for missing parts, contamination, wrong scale or displaced paths. Judge at actual size too: a detailed SVG that looks worse at 16 px is not an improvement.

## Boundaries

Whole screenshots and photos do not trace usefully. Low-contrast art can vanish during binarization: tighten the region, raise the scale, or invert light-on-dark input first. Use color tracing only for genuinely multicolor art. Live text, controls and data-driven content are rebuilt natively; the extracted asset is only the static artwork.
