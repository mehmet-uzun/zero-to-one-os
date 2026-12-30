# Prompting principles

Shared by every backend. Execution controls that only some backends expose (quality tier, input fidelity, masks, output format, seed) live in [backends.md](backends.md).

## Contents

- Structure
- Specificity policy
- Allowed and disallowed augmentation
- Composition and layout
- Constraints and invariants
- Text in images
- Input images and references
- Iterate deliberately
- Sets and consistency
- Avoiding generic looks
- Use-case tips

## Structure

- Consistent order: scene/backdrop, subject, key details, constraints, intended use.
- State the intended use (ad, UI mock, infographic, game texture) to set the polish level.
- For complex requests use short labeled lines (the schema in SKILL.md) instead of one long paragraph.
- A five-sentence fallback when the schema is overkill: subject (what is in frame and how much of it), medium and style, lighting and palette, composition (including empty space for a title), what to avoid.
- Asking for empty space where a caption or title will go is the most useful compositional instruction for posters, slides and headers.

## Specificity policy

- Specific, detailed prompt: normalize it into a clean spec; add no creative requirements.
- Generic prompt: add detail only when it materially improves the result.
- Treat the recipes in [sample-prompts.md](sample-prompts.md) as complete examples, not as the default amount of augmentation.
- For photorealism, say `photorealistic` and ask for concrete real-world texture: pores, wrinkles, fabric wear, material grain, imperfect everyday detail.
- Vague prompts fail predictably: "a business image", "neural network", "make a flowchart". Name the type, the components, the direction of flow and the labels.

## Allowed and disallowed augmentation

Allowed for generic prompts:

- composition and framing cues;
- intended-use or polish-level hints;
- practical layout guidance (negative space for copy, safe margins);
- reasonable scene concreteness that supports the request.

Never add:

- characters, props or objects that are not implied;
- brand names, palettes, slogans or story beats that are not implied;
- arbitrary left/right placement unless the surrounding layout supports it.

## Composition and layout

- Specify framing and viewpoint (close-up, wide, top-down, eye level, low angle) and placement only when it helps.
- Call out negative space when the asset needs room for UI or copy.
- For people, describe body framing, scale, gaze and interactions when they matter (`full body visible`, `looking down at the book`, `hands gripping the handlebars`).
- Avoid the reflexive "text left, image right" layout; centered-low, bottom-left over image, stacked center or off-grid offsets are often stronger.

## Constraints and invariants

- State what must not change (`keep the background unchanged`).
- For edits: `change only X; keep Y unchanged`, and repeat the invariants on every iteration to reduce drift.
- Lock identity explicitly for people and products: face, body, pose, hair, expression; or shape, silhouette, color, material, logo placement, proportions.

## Text in images

- Models misspell, garble or invent text. Prefer `No text, letters, numbers, punctuation, labels or UI copy anywhere.` and overlay real type in HTML/CSS, a slide tool or a layout tool.
- When text must be in the image: put literal text in quotes or ALL CAPS, give typography (style, weight, size, color) and placement, require verbatim rendering exactly once with no extra characters.
- Spell unusual words letter by letter.
- Prefer a model known for text rendering and a higher quality tier for small text, legends, axes and dense layouts.
- After one failed retry, switch to a text-free base and an overlay. Never present distorted text as correct.

## Input images and references

- Do not assume every image is an edit target. Label each by index and role: `Image 1: edit target`, `Image 2: style reference`, `Image 3: subject to insert`, `Image 4: blank size canvas`.
- Images given only for style, composition or mood mean generate with references, not edit.
- For compositing, describe the interaction: `place the subject from Image 2 next to the person in Image 1; match lighting, perspective and scale`.
- Order matters on many backends: the first reference is the primary style or content source, later ones are secondary, and a blank canvas at the target size goes last when used for size control.
- When the image comes from a platform screenshot, crop to the creative or tell the model to ignore interface overlays (progress bars, badges, player controls, surrounding titles).

## Iterate deliberately

- Start from a clean base prompt; change one thing per follow-up.
- Re-specify critical constraints when iterating.
- To refine instead of restart, pass the last output as a reference and describe only the change.
- Change the approach when several rounds fail on the same gap; parameter tweaks rarely fix a wrong composition or wrong model.

## Sets and consistency

- Lock a set guide before the first render (palette with hex, type mood and scale, frame and device scale, mode, lighting, texture, image treatment, radius, icon style).
- Keep identity fixed across the set; vary composition, emphasis, image placement and tempo.
- Label renders `X / N: <name>`; generate every item.
- Log composition anchor and background mode per item; the same anchor more than twice in a row, or the same background mode more than three times in a row, means the set reads as a template.
- Render a fresh detail view instead of cropping an earlier image.

## Avoiding generic looks

Name what to avoid when the subject invites clichés:

- purple-blue or pink-orange gradient defaults, neon glow without purpose, glass cards, floating blobs and orbs;
- cloned layouts, repeated identical stat cards, fake dashboards and charts;
- tiny unreadable text, too many pills, badges and micro-labels;
- filler copy ("elevate", "unlock", "next-gen", "seamless") and nonsense wordmarks;
- stock-photo clichés, full-color "luxury" that is only beige serif type.

## Use-case tips

Generate:

- `photorealistic-natural`: prompt as a real photo captured in the moment; use lens, lighting and framing language; ask for real texture; avoid studio polish unless requested.
- `product-mockup`: describe product, packaging and materials; clean silhouette and label clarity; verbatim text only if needed.
- `ui-mockup`: state the fidelity first (shippable mockup or low-fi wireframe), then layout, hierarchy and practical elements; avoid concept-art language. Never use it to depict a real product's existing UI.
- `infographic-diagram`: define audience and reading flow; label parts explicitly; verbatim text; colorblind-safe palette and encoding that is not color alone.
- `scientific-educational`: audience, learning objective, required labels, scientific constraints, arrows, scan-friendly whitespace. Illustration only, never data.
- `ads-marketing`: write it like a creative brief: positioning, audience, vibe, scene, exact tagline if text must appear.
- `productivity-visual`: name the artifact (slide, chart, workflow), the canvas and hierarchy, real labels and data, readable type.
- `logo-brand`: simple and scalable, strong silhouette, balanced negative space, no decorative flourishes. Prefer `logo-icon-identity`.
- `illustration-story`: define panels or scene beats; keep each action concrete.
- `stylized-concept`: style cues, material finish, rendering approach (3D, painterly, clay) without new story elements.
- `historical-scene`: location, date and period accuracy; constrain clothing, props and environment to the era.

Edit:

- `text-localization`: change only the text; preserve layout, typography, spacing and hierarchy; no extra words.
- `identity-preserve`: lock face, body, pose, hair, expression; change only the named elements; match lighting and shadows.
- `precise-object-edit`: name exactly what to remove or replace; preserve surrounding texture and lighting.
- `lighting-weather`: change only light, shadows, atmosphere, precipitation; keep geometry, framing and identity.
- `background-extraction`: clean cutout on genuine transparency; preserve fine edges and label text; no halos or restyling.
- `style-transfer`: name the style cues to keep (palette, texture, brushwork) and what changes; add `no extra elements`.
- `compositing`: reference inputs by index; say what moves where; match light, perspective and scale; keep the base framing.
- `sketch-to-render`: preserve layout, proportions and perspective; choose materials and lighting that support the sketch; add nothing new.
