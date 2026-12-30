# Prompts for generated mark candidates

Use generation for mascot and illustrative concepts that are hard to draw as code. Geometric symbols, monograms and icons are faster and more exact as SVG ([svg-marks.md](svg-marks.md)).

## Contents

- [Pictorial-only rule](#pictorial-only-rule)
- [Complexity budget](#complexity-budget)
- [Shape language and composition](#shape-language-and-composition)
- [Color and canvas](#color-and-canvas)
- [Mascot prompt skeleton](#mascot-prompt-skeleton)
- [Symbol concept skeleton](#symbol-concept-skeleton)
- [Candidate distribution and labels](#candidate-distribution-and-labels)
- [Delivery behavior](#delivery-behavior)

## Pictorial-only rule

Describe the requested visual as an image only. Never tell the generator that the image is a logo, brand mark, app icon, icon asset, or intended for any of those uses, and do not prepend use-case or asset-type lines that reveal it. Those words trigger presentation framing: badges, cards, mockup frames, fake text. The rule applies to the generation prompt only; the conversation and file names can say "logo".

Keep the negative constraints inside the main prompt as a natural-language `Constraints:` line; many backends have no separate negative-prompt channel.

## Complexity budget

- One dominant continuous outer silhouette from about **4-7 large basic shapes**. Merge or delete any shape that does not carry identity, expression or recognition.
- At most **one defining feature** (one pouch beak, one pair of curled horns, one broad visor). For limbless subjects (snake, ghost, blob) the feature is a silhouette gesture: one plump coil, one wavy hem.
- At most **two broad internal color regions**. Face: two simple eyes, and one tiny mouth only if the expression needs it. No eyebrows, highlights, nostrils, texture, outlines or decorative marks unless essential.
- Remove repeated feathers, scales, fur tufts, plates, buttons, screws, numbers and labels.
- Cute and simple decide: large head, compact proportions, soft cheeks, widely spaced simple eyes, calm friendly expression where fitting.
- Readable as a black silhouette and recognizable at **32 x 32**. If a feature turns to noise at that size, enlarge, merge or remove it.

## Shape language and composition

- Thick, rounded, weighty contours and broad color masses.
- No sharp corners, pointed ears or beaks, needle tails, thin antennae, thin smiles, narrow gaps or acute flame or feather tips. Every necessary tip ends visibly blunt and rounded.
- Show both members of paired features (ears, horns, wings, gills).
- Character upright, emerging from the assigned lower-left or lower-right corner, filling about 85-95% of the canvas. Cropping at the bottom or assigned side is fine when it strengthens the emergence. Never centered or bottom-centered unless the user asks. Never rotated or tilted.
- Prefer fewer, larger, softer forms over explanatory detail. Facial marks tiny and subordinate; no glossy hotspots.
- Graphic and simple, not clay, inflatable, plastic, plush, toy-like or photorealistic.

## Color and canvas

- Default exactly **three semantic colors** in the whole image: two subject colors plus one background. Reuse a subject color for facial marks; keep the second in one continuous defining region.
- Choose subject colors from the product context and subject; choose the background independently or from a user-supplied palette (supplied colors are reserved for backgrounds unless the user says otherwise).
- Unless vivid color is requested, lower the background saturation slightly: muted but clearly chromatic, never gray or muddy.
- Keep the subject, its facial marks and the background clearly separated. If a supplied background weakens separation, adjust subject colors first.
- Vary color strategies across a batch instead of repeating one neutral-heavy pair.
- Name the solid background color directly; do not use the words opaque, alpha or transparency in the prompt.
- Generate a direct 1:1 square with square outer corners at the backend's native square size; do not resample just to hit a pixel count.

## Mascot prompt skeleton

Fill `<background>`, `<subject>` and `<corner>`; keep every line, especially `Constraints:`.

```text
Create one complete full-bleed 1:1 square image.
Background: fill the entire square with solid <background>. Keep <background> visible in every open area and in the corners not occupied by the character; the assigned emergence corner must be occupied by the character.
Subject: place one extremely simplified, cute, endearing <subject> character on the background, reduced to one soft rounded continuous silhouette and one defining feature.
Complexity: use only 4-7 large basic shapes and at most two broad internal color regions. Use two simple eyes and add one tiny mouth only when it helps the expression. Remove every nonessential line, outline, anatomical detail, texture, and decoration. Keep the character readable at 32 x 32.
Color behavior: use exactly three semantic colors in the complete image: exactly two character base colors plus the background color. Organize both character colors into broad purposeful masses and reuse them for facial marks. Unless vivid color is requested, lower the background saturation slightly so it feels gently muted while remaining clearly chromatic and intentional. Keep the character, facial marks, and background clearly separated.
Composition: keep the character upright and emerging from the <lower-left or lower-right> corner, filling about 85-95% of the square so it remains visually dominant. Cropping at the bottom or assigned side is welcome when it strengthens the corner emergence. Preserve both paired identifying features. Never center or bottom-center the character.
Style: make simplification, cuteness, and lovable baby-like appeal the strongest qualities. Use large soft forms, compact proportions, thick rounded contours, and an ultra-clean graphic treatment. Prefer one clear shape over several explanatory details. Add an extremely subtle, almost imperceptible sense of depth.
Finish: show only the character on the full-canvas background, with clean surfaces and normal square outer corners.
Constraints: Use no text or watermark. Add no borders, frames, cards, or presentation masks. Include one character only, with no extra subjects or scenery. Use no fragile lines, sharp tips, unnecessary outlines, tiny details, or decorative marks. Add no photorealistic material, dramatic bevel, glossy hotspot, deep occlusion, extrusion, strong three-dimensional rendering, or external cast shadow. Keep the background solid and uniform, with no texture, vignette, or lighting variation.
```

The `Constraints:` line is load-bearing: detail creep (outlines, texture, extra colors, scenery) is the most common failure. Never trim it.

## Symbol concept skeleton

For exploring an abstract or pictorial symbol as a bitmap before redrawing it in SVG. Vector-friendly, still pictorial-only:

```text
Create one complete 1:1 square image.
Subject: a single flat graphic symbol of <metaphor or fused ideas>, built from a few large geometric shapes with one clear idea expressed through <negative space | a cut | a fold | construction geometry>.
Style: flat vector-style graphic, flat colors, minimal, strong silhouette, balanced negative space, crisp edges, thick shapes that stay legible when very small.
Color: <one or two colors> on a plain <background> background.
Composition: one symbol, centered, generous even margin.
Constraints: no text or letters unless "<exact letters>" are required; no gradients unless essential; no 3D; no mockup, card, badge frame or presentation board; no photorealism; no texture; no watermark; one symbol only.
```

For a lettermark, put the exact letters in quotes and spell unusual ones letter by letter; expect to redraw the letters in SVG anyway.

## Candidate distribution and labels

- Three directions accepted, six images: two per direction, labeled `A1 A2 B1 B2 C1 C2`; `A1 B1 C1` emerge from lower-left, `A2 B2 C2` from lower-right, so each direction is tested once from each side.
- One direction, six images: `A1`-`A6`, odd numbers lower-left, even numbers lower-right.
- A pre-authorized smaller batch with no direction chosen: one direction, `A1..AN`; state the direction and rationale.
- Any other even batch: split equally between corners. Odd batch: assign the extra candidate deliberately and record the imbalance.
- If the user changes quantity, directions or distribution, follow them without arguing for the default.
- Every candidate is a separate full-resolution square; never a grid or contact sheet in one call. Do not use earlier candidates as reference images when testing prompt-only reproducibility.

## Delivery behavior

- Treat each batch as one stochastic draw: generate every requested candidate once and deliver every result.
- Do not inspect results to block delivery, rank them compliant or non-compliant, auto-retry, or retouch them. Near-identical results are normal; deliver both.
- Report per candidate: label, direction and rationale, assigned corner, saved path, prompt and color mapping, dimensions (or "backend-native square" when only a URL is returned).
- Refinements or replacements only when the user asks for another draw. Run an independent check (`generated-image-judge`) only if the user asks for a compliance review.
- After approval the bitmap is a concept: redraw it as SVG for the deliverable.
