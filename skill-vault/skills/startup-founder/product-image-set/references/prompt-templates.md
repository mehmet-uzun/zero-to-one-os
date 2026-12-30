# Prompt templates for a product image set

Every prompt has three parts in this order: the fidelity lock (verbatim), the identity anchors from `identity-lock.md`, and one slot or edit block. Keep the lines that help and drop empty ones; do not add story, props or palette that the slot does not imply.

## Contents

- [Fidelity lock](#fidelity-lock)
- [Identity anchors line](#identity-anchors-line)
- [Labeled schema](#labeled-schema)
- [Slot templates](#slot-templates)
- [Edit templates](#edit-templates)
- [Iteration rules](#iteration-rules)
- [Claim guard](#claim-guard)

## Fidelity lock

Paste this exactly at the top of every prompt. `scripts/product_set.py check` fails a slot whose prompt does not contain it.

```text
Preserve the exact product identity from the reference image: shape, silhouette, color, material, logo/label placement, visible construction details, and proportions. Do not redesign the product. Do not add, remove, or relocate product features.
```

## Identity anchors line

One line built from `identity-lock.md`, for example:

```text
Identity anchors: cylindrical bottle, rounded shoulders, matte sage green (#8FA58A) body, brushed steel cap, label band centered at mid-height, single loop handle on the cap, height about 3x the diameter. Must not change: cap shape, loop handle, label position.
```

## Labeled schema

```text
Use case: product-mockup
Asset type: <marketplace main image | feature image | lifestyle image>
Input images: Image 1: product reference (identity source; do not redesign)
Scene/backdrop: <environment>
Subject: <the product, as anchored>
Style/medium: <premium product photography | natural lifestyle photography>
Composition/framing: <framing, placement, negative space>
Lighting/mood: <lighting>
Materials/textures: <as in the reference>
Constraints: <must keep / must avoid>
Avoid: <negative constraints>
```

Structure: scene, then subject, then details, then constraints. Use camera language for photorealism (lens, angle, depth of field). Add "photorealistic" and real-world texture only when the slot is a photo.

## Slot templates

### main (1:1)

```text
<fidelity lock>
<identity anchors line>
Use case: product-mockup
Asset type: marketplace main image
Input images: Image 1: product reference (identity source; do not redesign)
Scene/backdrop: seamless white to very light grey studio background
Subject: the product from Image 1, centered and fully visible
Style/medium: premium product photography
Composition/framing: centered, slight three-quarter angle only if the reference shows it, generous even padding, nothing cropped
Lighting/mood: soft studio lighting, clean highlights, soft natural contact shadow
Constraints: no props; no in-frame text; no watermark; keep label and logo exactly where Image 1 has them
Avoid: reflections that hide the label; colored background; extra objects
```

### feature (4:5)

```text
<fidelity lock>
<identity anchors line>
Use case: product-mockup
Asset type: feature image for one verified selling point: <fact from facts.json>
Input images: Image 1: product reference (identity source; do not redesign)
Scene/backdrop: clean, quiet background that keeps the detail readable
Subject: close-up of <the part that shows the selling point>
Style/medium: premium product photography, macro detail
Composition/framing: product visually balanced; if label space is needed, offset the product only slightly and leave intentional empty space on one side for designer-added labels
Lighting/mood: controlled studio light that reveals material and construction
Constraints: no rendered text, numbers, icons or badges; no certifications, measurements, materials or performance cues beyond the stated fact
Avoid: tiny unreadable text; exaggerated effects (splashes, glows, rays) that imply unverified performance
```

### lifestyle (4:5)

```text
<fidelity lock>
<identity anchors line>
Use case: photorealistic-natural
Asset type: lifestyle image
Input images: Image 1: product reference (identity source; do not redesign)
Scene/backdrop: <realistic environment matched to the product category>
Subject: the product from Image 1 in use or in place, as the focal point
Style/medium: natural lifestyle photography
Composition/framing: product clearly visible and in focus; realistic scale relative to hands, furniture or surroundings
Lighting/mood: natural light consistent with the scene
Constraints: preserve product scale and structure; a person or hand only if it explains use and does not cover the product or its label; no text; no watermark
Avoid: crowded scenes; props that compete with the product; brand logos other than the product's own
```

## Edit templates

Use these when the backend works as an editor on the reference photo. Label every input image by index and role.

### Clean packshot from a casual photo (background replacement)

```text
<fidelity lock>
Use case: precise-object-edit
Input images: Image 1: product photo (edit target)
Primary request: replace only the background with a seamless white studio background and a soft contact shadow
Constraints: change only the background; keep the product, its edges, label and colors unchanged; no text; no watermark
```

### Cutout on a transparent background

```text
<fidelity lock>
Use case: background-extraction
Input images: Image 1: product photo (edit target)
Primary request: clean cutout of the product on a genuinely transparent background
Constraints: preserve fine edges, label text and colors exactly; no halo; no restyling; no added shadow
```

If the backend cannot produce real alpha, generate on a flat key color that does not occur in the product and remove it with the transparency helper in `image-generate-edit`.

### Product into a supplied scene (compositing)

```text
<fidelity lock>
Use case: compositing
Input images: Image 1: product reference (identity source); Image 2: base scene
Primary request: place the product from Image 1 on <surface> in Image 2
Constraints: match lighting, perspective and scale of Image 2; keep the product identical to Image 1; keep the base framing unchanged; no extra elements
```

### Fix drift (identity-preserve iteration)

```text
<fidelity lock>
<identity anchors line>
Use case: identity-preserve
Input images: Image 1: product reference (identity source); Image 2: previous output (composition reference only)
Primary request: keep the composition of Image 2 but correct the product to match Image 1: <one specific drift, e.g. "the cap has two loops; Image 1 has one">
Constraints: change only <the drifted part>; keep everything else in Image 2 unchanged; product must match Image 1 exactly
```

## Iteration rules

- One targeted change per iteration; re-check against the reference after each.
- Repeat the full lock, anchors and invariants on every call; never shorten them.
- The original photo is always the identity source. A previous output may be attached only as a composition reference.
- Three attempts per slot, then report the remaining difference.
- Keep every prompt you actually sent in `prompts/<slot>.txt` (update the file before regenerating) so `check` validates what was used.

## Claim guard

Never state or imply, in prompt or picture, anything not listed in `facts.json`:

| Category | Examples to keep out unless verified |
|---|---|
| Certifications and approvals | certified, approved, compliance marks, standard numbers |
| Measurements and capacity | dimensions, volume, weight, battery, speed, percentages |
| Materials and ingredients | "organic", "BPA-free", "100% cotton", "non-toxic" |
| Performance | "waterproof", rating codes, "lasts 24 h", splashes or glows implying it |
| Health and regulated outcomes | before/after, clinical or medical cues, body changes |
| Social proof | awards, "best-selling", "#1", reviews, endorsements, real people |

Negative constraint lines (`Constraints:` and `Avoid:`) may name these categories; `check` skips those lines when it scans for claim-risk tokens.
