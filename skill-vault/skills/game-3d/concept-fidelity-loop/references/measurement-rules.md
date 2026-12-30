# Measurement rules for the judge and the self-check

Four rules that keep scores honest when a render is compared with a reference. Read them before the first judge round of a 3D build, and again when a metric and your eyes disagree.

## 1. One view is not evidence about a 3D model

Defects that exist only off-axis survive any number of front-only reviews: a part mounted at the wrong height, a prop passing through a body, a charm floating detached, a hole through a head that a silhouette-area test cannot see.

- Capture a turntable of at least 4 azimuths (0, 90, 180, 270 degrees; front, right, rear, left) for any object that is not planar. A missing required angle is a failed gate, not a warning.
- Flood-fill the background from the image border on each capture. Background the fill never reaches is enclosed by the object: a through-hole. It is a defect only where the object is not meant to have one (a ring or a door handle legitimately does).
- Check self-intersection of the exported meshes and that every attached part touches its parent socket (a measured anchor distance, not a look).
- Read what each gate did not measure (unsampled vertices, unmeasured attachments, missing azimuths) before believing a clean result.

## 2. Photo against render: pixel metrics are advice, not a verdict

When the reference is a photograph and the render is a procedural or real-time build, pixel-aligned signals (SSIM, edge overlap, silhouette IoU) are dominated by framing, background, scale and lighting, not fidelity. A faithful build can score as a reject because of a white photo background against a dark render.

- Do not chase a global pixel score in this mode: optimizing for it distorts the model while trying to match something that cannot be matched.
- Judge each round against its own goal with image reading: does the silhouette read, is each part present, is the palette on tone.
- Trust palette distance, perceptual hash and part presence. Use IoU only after scale and translation alignment. Treat SSIM and edge overlap as advisory.
- When two instruments disagree, investigate; the newer metric is not automatically right.

## 3. Small details are measured on their visible footprint

A full-frame comparison at a coarse grid (for example 64x64) makes a detail a few pixels wide disappear before any comparison happens.

- For a small, identity-defining feature (a tear, a spar, a fang, an eye), crop its region at 128 px or more and compare crops, and make the feature a named critical check: one critical feature failing fails the round even when the global score is high.
- Measure a component on its visible footprint: render the full frame, render it again with only that component hidden, and take the pixels that differ. An isolation render shows parts that are hidden in the real frame and charges the model for geometry the reference cannot contain. Keep isolation renders for structural questions (is the part present, are left and right consistent).
- A dark-pixel ratio cannot separate material from shadow on a concave feature (an ear, a cavity). Before using a colour ratio as a gate, bucket the reference's dark pixels by their minimum channel: a material clusters near black, shading spreads over mid grey. Report concave features only.
- If the feature covers 1-2 pixels in the reference, the honest result is "insufficient reference resolution". An upscaled image is an invention, not ground truth.

## 4. Passing a 2D gate is not proof of realism

A silhouette, colour and tone gate cannot see edge sharpness, cross-section thickness, bevels, grind or material response. A build can pass at a high score and still read as a flat toy in a three-quarter view.

- Never report a 2D-gate pass as done. Look at a three-quarter render and write down what the gate does not measure.
- Typical failure cues: matching silhouette with perfectly sharp constant-thickness edges, correct colour with the wrong surface response (plastic where metal is meant), missing depth cues.
- State exactly what changed each round, with values, and what still does not match. Say "improved", not "done", until the exit row applies.

## Correction budget

Derive the number of corrections from `log.md`, never from memory: count the rounds whose decision was to apply directives. Default caps: 3 corrections against the same gap or tier and 6 in total. Reaching either cap is a hard stop: report the reason and ask the user for input or a different approach (new reference, manual modeling, accepted approximation).
