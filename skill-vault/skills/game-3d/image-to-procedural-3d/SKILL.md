---
name: image-to-procedural-3d
description: "Rebuild the object in one reference image as a code-only procedural Three.js model (TypeScript THREE.Group factory), pass by pass with side-by-side review. Görselden kodla 3B model, referans fotoğraftan Three.js nesnesi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Image to procedural 3D

Turn one reference image of an object into a `THREE.Group` factory built from primitives, extrusions, curves and shaders, in staged passes from blockout to optimization, with a reference-versus-render review after every pass. This is reconstruction by code, not photogrammetry, mesh extraction or downloaded art.

## When to use

- A photo, screenshot or render of one object (prop, tool, vehicle part, plant, mechanical part, stylized character) and the user wants a procedural Three.js model of it.
- Detail-accurate rebuild of a prop for a game, a product viewer or a hero render, where every identity-defining detail must be traceable to the image.
- An analysis-only verdict: is this image a suitable 3D target, how complex is it, what would the build plan be.

## When not to use

- A whole 3D scene, game or page that must converge to approved concept art and a frame-rate target: `concept-fidelity-loop` (it can call this method for a hero asset).
- A 2D image to generate or edit: `image-generate-edit`.
- Seeded model-free art, shaders as art, particle sketches: `generative-code-art`.
- Exact meshes, photogrammetry, scans or manufacturing-grade dimensions: say it is out of scope; the result here is an approximation.
- Scoring a single render against a reference without building: the `generated-image-judge` recipe.

## Requirements

- An image the host can read, plus a way to render the model and capture a PNG at a chosen camera (a dev server with a browser automation tool, Playwright, or headless Chromium). Without screenshots the passes cannot be reviewed: say so and stop at the spec.
- TypeScript and plain Three.js (or the project's wrapper). No paid service is needed.
- Optional: `python3` (3.10 or newer, standard library only) for [scripts/pass_ledger.py](scripts/pass_ledger.py), the pass and correction ledger. Check it with `python3 scripts/pass_ledger.py selftest`.
- The method is token-heavy (many passes, each with a render and a comparison). Say so at the start and agree an object complexity tier.

## Quick reference

| Stage | Output | Gate to leave it |
|---|---|---|
| 1. Suitability | pass, conditional or reject | [references/analysis-and-contract.md](references/analysis-and-contract.md) rubric |
| 2. Observation | layered notes, unknowns list | Observation kept apart from inference |
| 3. Quality contract | complexity tier, minimum counts, detail inventory | Counts reached before any code |
| 4. Spec | component tree, materials, pivots, sockets | Every detail maps to a component or material field |
| 5. Passes | blockout, structure, form, material, surface, lighting, interaction, optimization | One pass unlocked at a time |
| 6. Review | turntable, comparison sheet, scores, one decision | [references/review-gates.md](references/review-gates.md) |

## Steps

1. **Check the target.** Is it one obvious object, large enough in frame, with a readable silhouette and visible materials? Pass, conditional (one view of a symmetric object, some occlusion, stylization accepted) or reject (ambiguous, a scene, key shape hidden or blurred, smoke, liquid, glass caustics, lace, or a demand for an exact mesh). For a humanoid subject do not reject for hair or cloth; ask the accepted stylization level (realistic about 7.5 heads, stylized 5-6, chibi 2-3) and ask for front, side and back views when the pose needs them. For a catalogued item (a model number, a product SKU) get the exact catalogue name first; a name in the image is not the identity.

2. **Observe before coding.** Work the eight layers in [references/analysis-and-contract.md](references/analysis-and-contract.md): identification, form and silhouette, macro to meso to micro parts, spatial relationships, PBR materials, color and finish, identity-defining features, and what the single view hides. Facts and inferences go on separate lines; use object-space words (front, rear, lateral), never left or right of the photo; use measurable 3D vocabulary, never "nice" or "shiny".

3. **Write the quality contract.** Score complexity (silhouette, parts, hierarchy depth, repetition, material layers, local detail, occlusion, action readiness), pick a tier, and set the minimum counts from the table in the reference. Enumerate identity-defining small details (gloss, bevels, fasteners, linework, stains) by scanning the image zone by zone; each detail must later map to a component feature or material override, never to prose only. Write the failure modes that block `continue`.

4. **Author the spec.** Component tree with a topology class and a primitive for each part (a continuous organic form is not a box), materials as PBR channels with local overrides, pivots, sockets and the review viewpoints. Replace generic review targets with the object's real identity systems: at most 5 critical and 3 important per pass. Validate before generating code: a complex object with one root, no repetition and no local overrides is not implementation-ready even if the JSON is valid. Keep reconstruction data (the spec) separate from renderer objects, and seed all procedural noise.

5. **Build one pass at a time**, in this order: blockout (clay, no materials), structure, form refinement, material, surface, lighting, interaction (explodable and clickable parts, pivots, sockets), optimization (triangle budget, instancing, decimation before skin binding). Only the current pass may change. Prefer primitives, `Shape` extrusions, curve and tube sweeps, instancing, displacement and generated canvas textures before any external asset. For a surface that must match a specific pattern (a painted skin, a decal), put the reference's own de-lit pixels on the mesh instead of inventing a procedural look.

6. **Review every pass** with [references/review-gates.md](references/review-gates.md): turntable of at least 4 azimuths, hole, self-intersection and attachment checks, silhouette and palette numbers as advice, a side-by-side comparison sheet read by the model, per-feature scores. The model gives the visual score; scripts and metrics never do. A failed critical feature blocks `continue` even when the global score is high.

7. **Record one decision per pass:** `continue`, `refine-spec` (the spec is wrong or shallow: fix it, do not patch code around it), `refine-code` (the spec is sound, the geometry or material is wrong), `request-input` (hidden geometry, unreadable material, exact text or branding) or `stop`. Log it with the ledger:
   ```bash
   python3 scripts/pass_ledger.py init --file .proc3d/ledger.json --reference <image>
   python3 scripts/pass_ledger.py record --file .proc3d/ledger.json --pass blockout --action refine-code --score 0.62 --evidence shot-front.png --evidence cmp-1.png --summary "guard 0.08 too short"
   python3 scripts/pass_ledger.py status --file .proc3d/ledger.json
   ```
   The ledger derives the correction count from its own records and stops at 3 corrections per pass and 6 in total (exit code 3). A hard stop means: report why, then ask for input. Never rebuild progress from memory of the chat.

8. **Finish honestly.** Before saying done, check the part tree against the spec (every component exists as a named, selectable part, no two fused, no unnamed meshes), then report: what was built, per-region confidence, what the single view could not show, what is approximate or stylized. A passing gate is not proof of 3D realism.

## Verification

- A suitability verdict, the observation notes with unknowns, the quality contract and the validated spec exist before the first pass renders.
- Every pass has a render, a comparison sheet, a turntable (non-planar objects), a score with per-feature scores, and one recorded decision. `python3 scripts/pass_ledger.py status` shows counts within the caps.
- The final model is typechecked or built, rendered once at a three-quarter view, and the part tree matches the spec. State the fidelity on the 0-1 scale in [references/review-gates.md](references/review-gates.md); do not claim 0.9 or more from one ambiguous image.
- "Cannot reach the requested fidelity from this image" is a valid result; name the blocker and ask for more views, a cleaner image, accepted stylization or a narrower target.

## Pitfalls

- One-shotting the whole mesh instead of passes; later passes then hide earlier mistakes.
- Judging only from the reference angle: off-axis defects (a hole through a head, a hat at hip height, a detached charm) survive any number of front-only reviews.
- Chasing a photo-versus-render pixel score; framing and lighting dominate it (see the review reference).
- Treating a passing 2D gate as realism evidence; look at a three-quarter render.
- Mirroring a left part by rotating it: a left-right pair is a reflection (negate the lateral axis only) and flips triangle winding, which must be flipped back.
- Reading baked highlights and shadows as albedo; calling shiny plastic metal.
- Floating primitives where the silhouette needs one continuous surface (head, cloth shell, tail).
- Claiming "done" when only "improved"; say exactly what changed, with values, and what still differs.
- Installing helper tools, cloning repositories or uploading the reference image to an external service to get a mesh: not part of this method. If a neural image-to-mesh tool is wanted, ask the user first; its output is a static mesh without a rig and never replaces the procedural factory.

## References

- [Analysis and quality contract](references/analysis-and-contract.md): eight-layer observation protocol, complexity minimums, detail inventory.
- [Review gates](references/review-gates.md): turntable, silhouette and interior checks, small-detail microscope, correction rules, fidelity scale.
