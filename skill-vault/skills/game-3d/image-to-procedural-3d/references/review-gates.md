# Review gates and self-correction

Scripts and metrics enforce structure; the model reads the images and gives the visual score. Never let a script score visuals.

## Order of every review

1. Capture the render at the pass's review viewpoint(s).
2. Cheap measurements first (below), then one side-by-side sheet (`magick reference.png render.png +append cmp.png` or Pillow) read by the model once.
3. Choose at most 5 critical and 3 important features for this pass and score each, plus the global image and the relevant layers.
4. Decide the root cause (spec, code, light and camera, missing evidence, performance trade-off), pick exactly one action, record it.

`continue` needs: a render, a comparison sheet, a global score at or above the threshold you set in the contract, and every critical feature at or above its own threshold.

## Cheap measurements (advice, not verdict)

| Check | Detail |
|---|---|
| Silhouette IoU | Useful only after scale and translation alignment; about 0.85 is a sensible bar for a same-pose render, and it is computed from the outline cells only (about 11 percent of the figure), so it cannot see the interior |
| Aspect ratio and scale delta | Within about 5 and 8 percent |
| Per-part color | CIELAB delta E under about 20 against a photograph (lighting gap), gated only from the material pass on; blockout and structure passes are clay |
| Interior difference | Compare appearance inside the silhouette by height bands; a model with its face deleted can score the same outline IoU as the finished one |

## Photo against render

Pixel-aligned signals (SSIM, edge overlap, IoU) are dominated by framing, background, scale and lighting. A faithful build can read as a reject because of a white photo background against a dark render. Do not optimize toward the global score. Judge each pass against its own goal (does the silhouette read, is each part present, is the palette on tone); trust palette distance, perceptual hash and part presence; treat SSIM and edge overlap as advisory. When two instruments disagree, investigate before trusting the newer one.

## Off-axis and placement gates

One viewpoint is not evidence about a 3D model. For every non-planar object:

- Capture a turntable at 0, 90, 180 and 270 degrees (tolerance about 5 degrees). A missing required angle fails the gate.
- Flood-fill the background from the image border; background pixels the fill never reaches are enclosed by the object (a hole). Require both an absolute pixel count and a minimum area fraction before flagging, so edge speckle does not trip it. A ring or a handle legitimately has through-holes: declare them.
- Check silhouette area across the orbit (a flat plane faking a volume collapses when orbited; flag below about 15 percent of the front area).
- Export mesh vertices and test self-intersection; check each attachment's measured anchor distance against its parent socket.
- A left-right pair is a mirror, not a rotation: negate the lateral axis only and flip triangle winding back; check the pair is not wrong the same way on both sides.
- Read what each gate did not look at (unsampled vertices, unmeasured attachments, missing azimuths) before believing a clean result.

## Small details need a different instrument

Coarse grids (for example 64x64) erase a detail a few pixels wide before any comparison.

- Crop the feature's region at 128 px or more in both images; make each identity feature a named check; one failing critical feature fails the iteration whatever the global score.
- Measure a component on its visible footprint: render the full frame, render again with only that component hidden, take the differing pixels. An isolation render shows parts hidden in the real frame and charges the model for geometry the reference does not contain (a measured case: wings read twice too thick until measured on the footprint, then within tolerance).
- Never gate color on a concave feature by a dark-pixel ratio: bucket the reference's dark pixels by their minimum channel; a material clusters near black, shading spreads over mid grey.
- Roughness cannot be gated from an image with unknown lighting; keep it report-only.
- Zoom cannot create information: a 1-2 pixel feature in the reference gives "insufficient reference resolution", not a score.
- Aggregate by the worst, never the average: critical feature, then worst patch, worst component, worst view.

## 2D gates are blind to 3D realism

Silhouette, color and tone gates cannot see edge sharpness, cross-section thickness, bevels, grind or material response. A constant-thickness slab with a perfect outline reads as a toy cutout in a three-quarter view. Never report a 2D pass as done: look at a three-quarter render and write down what the gate does not measure.

## Decisions

| Action | Use when |
|---|---|
| `continue` | Gates and thresholds met for this pass |
| `refine-spec` | A component is missing or invented, wrong primitive family, wrong proportions or frame, under-specified material, missing local features, evidence refs absent or contradicted by the image |
| `refine-code` | The spec is clear but geometry is wrong, a material parameter is not implemented, masks or noise or wear are missing in code, pivots do not match, render artifacts, performance fixes that keep the spec |
| `request-input` | The image hides essential geometry or material, exact text or branding is required, the fidelity is incompatible with one image |
| `stop` | Target reached, the user accepted the approximation, or the rest needs new references, manual modeling or non-procedural assets |

## Correction budget

Corrections are counted from the ledger records (`refine-spec` and `refine-code`), never from memory. Caps: 3 per pass, 6 total. Reaching either is a hard stop: report the reason and ask. Stop earlier on a repeated defect (the same gap named again), oscillation (a fix undone by the next fix) or a plateau (no gain over two corrections), and escalate to `request-input`.

## Fidelity scale

| Score | Meaning |
|---|---|
| 0.2 | Rough primitive placeholder |
| 0.4 | Silhouette recognizable, structure incomplete |
| 0.6 | Macro and meso forms mostly right, material and detail weak |
| 0.75 | Reads correctly, local details approximate |
| 0.85 | Strong procedural match for real-time use |
| 0.95 | Near-reference; usually needs several views or manual art |

Do not claim 0.9 or more from one ambiguous image unless the object is simple and symmetric.

## Transparency

Each pass, list what changed (with the values or coordinates), why, and what still does not match. Say "improved", never "done", until the target is met. The user must be able to trace which decision led to an error.
