---
name: concept-fidelity-loop
description: "Iterative build-screenshot-judge loop that converges a 3D scene, game or visually heavy web page to approved concept art until score and frame-rate targets are met. Konsepte sadakat döngüsü, 3B sahne cilası, sahneyi konsept görsele benzet."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Concept fidelity loop

Drive a real-time visual build (3D scene, browser game, WebGL app, visually heavy page) to the look of an approved concept image through a measured loop: concept, one strong build, same-resolution screenshot, honest self-check, independent gated judge, directives, repeat until the score and frame-rate targets are met.

## When to use

- The user wants a game, scene or app built to a very high graphical bar, or says "make it look like this concept".
- A follow-up polish pass on an existing visual product (see step 9).
- A scene "looks fake" and incremental tweaks have stopped helping.

## When not to use

- General app functionality, 2D UI layout, accessibility or non-visual quality: use the frontend and UI review methods.
- A one-off image to generate or edit: use the `image-generate-edit` method.
- Scoring a single generated asset without a build loop: use the `generated-image-judge` recipe directly.
- Seeded, model-free code art: use the `generative-code-art` method.

## Requirements

| Need | Default (free or local) | Optional |
|---|---|---|
| Concept image | The `image-generate-edit` method with the host's built-in image tool, a connected image server, or a local diffusion server (`local-diffusion-workflows`) | Paid image API, only with the user's approval |
| Live screenshots | `python3 -m http.server` plus any browser automation that can set the viewport and capture a PNG (browser MCP server, Playwright, headless Chromium) | - |
| Judge | A fresh subagent that can read images, running the `generated-image-judge` recipe in comparison mode | - |
| Composite for single-image readers | Pillow or ImageMagick | - |
| Asset modeling | Hand-written geometry and shaders | A scriptable 3D modeling tool for sculpted assets |

- If no image generation is available, ask the user for a concept image. If screenshots or image reading are unavailable, say so before building and stop; the loop cannot be judged without them.
- The loop is token-heavy. Say so at the start, especially when no time budget is given.

## Quick reference

| Stage | What happens | Artifacts in `.fidelity-loop/` |
|---|---|---|
| 1. Target | Get or confirm the description | `log.md` |
| 2. Concept | "In-engine screenshot" concept, failure-mode review, user confirmation | `concept.png` |
| 3. Budget | Record time budget and start time | `log.md` |
| 4. Build | Implement the whole concept in one strong pass | source, `plan.md` |
| 5. Screenshot | Live build at the concept's resolution | `round-N.png` |
| 6. Self-check | Surface-by-surface audit before judging | `log.md` |
| 7. Judge | Gated ladder score with actionable directives | `verdict-N.md` |
| 8. Iterate or exit | Apply directives or stop on an exit criterion | `log.md` |

## Steps

1. **Target.** If the user described the scene, game or app, proceed; ask only when it is too vague to draw a concept from. Create `.fidelity-loop/` for working files and add it to the project's ignore file unless the user says otherwise. Start `log.md` with the target, platform, resolution and frame-rate target (for example 60 fps desktop browser, 120 fps on modern mobile).

2. **Concept image.** The concept is the look of a current high-end game running in real time, not stylized concept art: physically plausible materials (wet stone, brushed metal, cloth, glass) with real roughness and normal detail, correct proportions, atmosphere (fog, haze, rain, dust, volumetric light), cinematic lighting with a clear key light and rich shadows. Generate it with the `image-generate-edit` method and avoid both failure modes:

   | Failure mode | Looks like | Why it hurts |
   |---|---|---|
   | Overbaked | Photographic clutter, film grain, hundreds of unique small objects, detail on every surface reading as noise | A real-time build with modeled assets cannot match it, and it does not look good |
   | Oversimplified | Toy or cartoon look, flat shading, blobby primitive shapes, empty surfaces | Boring target; the result will not impress |

   Aim between them: surfaces and materials that shaders render well, strong atmosphere and lighting, an interesting palette, and a few focused hero elements with fine detail (not every element fighting for attention). Prompt for an "in-engine screenshot" more than "concept art" and discourage noise and grain. Review the image; if it hits a failure mode, send it back in edit mode with the specific fix. Save as `.fidelity-loop/concept.png`. If you generated it, show it and get the user's confirmation before building.

3. **Time budget.** If the user gives a budget, record the start time (`date`) and check the clock between rounds. Never trade visual fidelity for the deadline and never rush half-done work to the judge; parallelize independent assets with subagents instead. Meaningful, beautiful progress at the deadline beats a complete but ugly result. Without a budget, run until an exit criterion.

4. **Build in one strong pass.** Implement the concept across every ladder tier at once: composition, lighting, materials, details. Write plans and intermediate notes to `.fidelity-loop/plan.md`.
   - Sculpt and model key assets carefully; simple shapes look blocky, shiny, flat and fake. Do not be lazy with environment details (scenery, flooring, buildings); tiny details and texturing need custom work.
   - If a scriptable 3D modeling tool is installed and the concept has complex 3D assets, model them there; delegate complex independent assets to subagents.
   - Use external models, textures or HDRIs only when the user allows it and the license permits; if unspecified, assume no external assets from the web.
   - Generate textures, normal maps and skyboxes with the image method when procedural ones look worse.

5. **Screenshot.** Serve the build (`python3 -m http.server 8000` in the build directory for static builds), open it with browser automation at exactly the concept's width, height and aspect ratio, wait for load, then let the scene settle (asset streaming, shader compilation, animation warm-up; 2-5 s is typical). Save as `.fidelity-loop/round-N.png`. A different resolution or aspect makes the comparison unfair and the verdict noisy. For a non-planar 3D object, one angle is not evidence: also capture a turntable of at least 4 azimuths (front, right, rear, left) and check for holes, self-intersection and detached parts ([measurement rules](references/measurement-rules.md), rule 1).

6. **Self-check before judging.** Put `round-N.png` and `concept.png` side by side and audit honestly, surface by surface and object by object:
   - Big: missing or wrong objects, scale, perspective, camera, positioning.
   - Small: rendering glitches, flat untextured surfaces, ugly lighting, weak contrast, washed-out or oversaturated color, speckles, harsh shadows.
   Log the findings and a judge-readiness verdict in `log.md`. Submit only when you are confident the score improved significantly; otherwise fix first. When the concept is a photograph and the build is rendered, pixel metrics (SSIM, edge overlap, IoU) are advisory only; frame, background and light dominate them. Measure small identity-defining details on their visible footprint (full frame minus the frame with that component hidden), not on an isolation render. Details in [references/measurement-rules.md](references/measurement-rules.md).

7. **Judge in a fresh context.** Spawn a new subagent each round (clean context keeps it objective and cheap) and run the `generated-image-judge` recipe in comparison mode. Pass:
   - the concept, the latest screenshot, and from round 2 on the previous screenshot and the previous verdict;
   - the instruction to stay consistent with earlier verdicts and to mark every previous directive LANDED, PARTIAL or NOT DONE.

   The recipe scores on a gated ladder: Tier 1 shape and layout (0-3), Tier 2 light and color (3-5), Tier 3 materials and surfaces (5-7), Tier 4 fine detail (7-9), Tier 5 indistinguishable (9-10). A tier's cap holds until every lower gate fully passes. If the recipe cannot be loaded, brief the judge as an art director with this ladder, the gate rule ("don't round up") and the output contract below; Tier 1 passes when every major element sits in the right region (within about 10% of frame width or height) at roughly the right size (within about 25%). If the judge's image reader accepts one image per call, it composites concept and screenshot side by side first (`magick concept.png round-N.png +append compare-N.png`, or Pillow).

   Expect this output and reject a verdict that lacks it: score on line 1; "Tier N" (highest fully passed gate) on line 2; the LANDED / PARTIAL / NOT DONE list when a previous verdict exists; "Blocking:" with the next gate's failures, each naming the element, the change and its magnitude ("Rocks: replace the stacked ovoid boulders with one continuous fractured slab; cracks 2-5 cm wide with dark interiors; add surface texture"); then at most four further directives ordered by points recoverable. If the judge could not review, it returns no score; fix the input and rerun instead of guessing. Save the verdict as `verdict-N.md`.

8. **Apply directives or exit.** Record round, elapsed time, changes, score, tier and frame rate in `log.md`, then take the first matching row:

   | Condition | Action |
   |---|---|
   | Score >= 8 and frame rate meets the target | Done. Show the user the latest screenshot, score and measured frame rate; ask whether they want more rounds |
   | Score >= 8, frame rate below target | Optimize: lossless wins first (draw-call batching, instancing, texture compression, culling), then minimal-visual-impact ones (shadow map size, post-processing resolution). Re-judge to confirm no visual regression |
   | Stall approaching: best score has not improved a full point in 2 rounds, or the judge named the same gap 3 times | Stop parameter tweaks. Ask what about the approach caps the score and make one structural change this round: swap asset strategy (sculpt or, if allowed, real models, textures, HDRIs), rewrite the lighting model, rebuild the composition, change the camera. Self-check carefully; big changes break things. Repeat tuning only if you can say why it will work this time |
   | Correction cap: 3 correction rounds against the same gap or tier, or 6 in total (counted from `log.md`, not from memory) | Stop. Report the reason and ask for input: new reference, manual modeling, or an accepted approximation |
   | Stalled: a structural change was already tried and the score is flat for 3 rounds, or the judge demands the intractable (for example ray tracing on a GPU-less machine) | Stop. Tell the user why progress is blocked and give options |
   | Otherwise | Address all or most heavy-hitting gaps in one round, not only the top one; rounds are expensive. Prioritize what moves the score most (lighting, textures, mesh detail). Loop to step 5 |

   Regression rule: revert only when the score dropped a full point or more. A smaller dip is judge noise, and reverting a whole round throws away good changes with bad. If one change clearly regressed, undo just that change.

9. **Follow-up loops on an existing product.** Do not invent a new concept in a vacuum; it will drift from what exists. Capture a live screenshot of the current product and ask the image method to render the best possible version of that exact shot (current screenshot in, high-end real-time version of the same framing out). Use that as the new concept and run steps 3-8. Several screens can run parallel judge loops on request, at higher token cost.

## Measuring frame rate

Run in the page through the browser automation's script evaluation, while the camera or animation moves as it will in use:

```js
await new Promise(done => {
  let frames = 0; const t0 = performance.now();
  function tick(t) { frames++; if (t - t0 < 5000) requestAnimationFrame(tick); else done(Math.round(frames * 1000 / (t - t0))); }
  requestAnimationFrame(tick);
});
```

Take the lowest of three runs. Headless or software-rendered WebGL under-reports; measure on a headed browser on hardware representative of the target platform, and label any other measurement as indicative only.

## Log entry template

```markdown
## Round N  (elapsed 00:42)
Changes: <what changed and why>
Self-check: <findings, judge-ready yes/no>
Verdict: score 6.5, Tier 3; Blocking: <...>
Frame rate: 58 fps (headed, target 60)
Decision: <next action from the step 8 table>
```

## References

- [Measurement rules](references/measurement-rules.md): turntable and placement checks, photo-versus-render metrics, visible-footprint measurement of small details, the 2D-gate blind spot, correction budget.

## Verification

- `.fidelity-loop/concept.png` exists, passed the failure-mode review, and was confirmed by the user if generated.
- For a non-planar 3D build, every judged round also has a turntable of at least 4 azimuths.
- Every round has `round-N.png` at the concept's resolution, a self-check entry, and `verdict-N.md` with score, tier and directives.
- The loop ended on an explicit exit row from step 8; the final screenshot, score and measured frame rate (with how it was measured) were shown to the user.

## Pitfalls

- Building against an overbaked or oversimplified concept; fix the concept first.
- Sending half-baked screenshots to the judge; the self-check gate exists to save rounds.
- Screenshot resolution or aspect different from the concept.
- Capturing before the scene has loaded and settled.
- Tunnel vision on incremental tweaks after the judge says the approach is off; use the stall rule.
- Reusing one judge context across rounds; it drifts and anchors on its own earlier text.
- Reverting a whole round over a sub-point dip.
- Reporting frame rate from a headless or software-rendered run as final.
- Treating a passed 2D gate as proof of realism; name what the gate does not measure and look at a three-quarter render ([rule 4](references/measurement-rules.md)).
- Judging from a single camera angle, or chasing a photo-versus-render pixel score.
