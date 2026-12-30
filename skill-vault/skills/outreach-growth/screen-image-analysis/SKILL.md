---
name: screen-image-analysis
description: "Inspect and measure an existing screenshot or image: crop and zoom, element position, diff between two images, exact pixel color and geometry, OCR of long screenshots or chat history. Not image generation. Görüntü incele, iki görüntü farkı, piksel ölçümü, renk, uzun ekran görüntüsü OCR."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Screen image analysis

Examine an existing image from coarse to fine with your own vision, and take every pixel-level fact (position, color, difference, size) from a measuring script, never from prose.

## When to use

- Questions about a screenshot or image: what is shown, what text it contains, where an element is, what changed between two captures.
- Exact values are needed: a color, an offset, a box, a changed region.
- A tall scrolling screenshot, log or chat history must be transcribed without losing text at chunk edges.
- A UI or graphic must be rebuilt from a reference and then checked against it.

## When not to use

- Making new images: `screen-capture` to capture, an image generation tool to create.
- Driving an app: `desktop-operator` (it calls this skill when it needs a box or a crop).
- PDFs and exported documents: use a format-aware document parser instead of image OCR.

## Requirements

- python3 with Pillow (`pip3 install pillow`) for every script; numpy for `extract_fg.py` auto mode only.
- Optional: `vtracer` (`pip3 install vtracer`) for `trace.py`.
- Optional and off by default: a compatible vision-model endpoint you configure yourself (it may be paid and it sends the image to that provider: get the user's consent first). You can already see images, so none of this is required. Box coordinates from such models arrive on a 0-1000 grid and the axis order differs by model family (some return y first, some x first): select the order per model before scaling to pixels.

## Steps

1. **Work from a durable copy.** If the image is in a temp path, copy it into the working directory first so it stays reachable. If you only hold a description of an image and the file still exists, look again yourself instead of reasoning past a missing detail. If the file is gone, say so, do not guess.
2. **Look coarse to fine.** One full-image pass for layout and inventory. For any element that matters, crop it (`scripts/crop.py`) and look at the crop: a crop puts all your attention on one detail and small text and icons become readable. Use `--scale 4` for tiny icons.
3. **Use the provided scripts instead of hand-written pixel code.** Do not rewrite cropping, diffing or palette code ad hoc.

| Question | Script |
|---|---|
| Cut a box into its own file | `python3 scripts/crop.py img --region X1,Y1,X2,Y2 [--scale N] [-o out.png]` |
| What changed between two images | `python3 scripts/pixel_diff.py before.png after.png [--grid 6] [--top 5] [-o heat.png]` |
| Which colors dominate, which candidate value fits | `python3 scripts/dominant_colors.py img --region ... [--candidates '#F9FAFA,#F5F5F5']` |
| Mark located elements with ids | `python3 scripts/annotate_boxes.py img 10,20,110,60 200,20,300,60` |
| Transparent icon or logo from a screenshot | `python3 scripts/extract_fg.py img --region ... [--mode dark] -o icon.png` |
| Exact vector geometry of a flat shape (optional) | `python3 scripts/trace.py img [--polygon] [--region ...] -o out.svg` |
| Split a tall image for transcription | `python3 scripts/split_long_image.py page.png [--mode chat]` |

4. **Compare in the right order.** For "what changed", run `pixel_diff.py` first to get the region, then crop and look at that region to read what the change is. A one-word badge or a small shift is exact for the diff and a rounding error for visual judgment.
5. **Take the number from a tool.** Colors from `dominant_colors.py`: name the color by eye, supply the candidate palette your label implies, and take the winner. Sizes and offsets from boxes you measured on the pixels, not from description. Never report styling you only imagined (a border, syntax coloring in a monochrome block).
6. **Long images.** Read [long screenshot OCR](references/long-screenshot-ocr.md): split, read each chunk yourself, merge only duplicated overlap, audit every risky boundary, mark `[unreadable]`.
7. **Rebuilding UI or graphics from a reference.** Read [restoring UI](references/restore-ui.md) and [extracting graphics](references/restore-graphic.md). Always compare the result against the original reference, never against your previous render.
8. **Label what you located.** Draw numbered boxes and refer to "box 3" afterwards. Keep only the latest image in context and delete or ignore older ones.

## Verification

- Every pixel-level claim names the script and its output (percentage, hex value, box).
- Crops you reasoned from were actually opened and looked at.
- For a transcription: first and last lines checked against the source edges, every risky boundary reviewed, unreadable text marked, nothing silently corrected.
- Boxes were checked against the image dimensions (and the high-DPI ratio if they will feed clicks, see `desktop-operator`).

## Pitfalls

- Treating a description of a pixel fact as measurement: it is a guess until a script says it.
- Aggregate diff percentage as acceptance target: it is a locator, not a goal. Stop when only antialiasing and subpixel differences remain.
- Box edges: model or eyeballed boxes are not exact to the last pixel; use centers for clicking and tools for exact edges.
- Transparent images composited on black produce a huge phantom diff: the scripts composite on white, do the same elsewhere.
- Tracing whole screenshots or photos: only flat, high-contrast shapes trace usefully, text becomes curves.
- Sending an image to a third-party vision endpoint without the user's consent, or fabricating image content when no tool or file is available.
- Cutting tiny OCR tiles: keep enough height for local context.

## References

- [Long screenshot OCR](references/long-screenshot-ocr.md)
- [Restoring UI from a reference image](references/restore-ui.md)
- [Extracting or rebuilding a graphic](references/restore-graphic.md)
- Related: `screen-capture`, `desktop-operator`.
