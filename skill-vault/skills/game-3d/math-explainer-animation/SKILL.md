---
name: math-explainer-animation
description: "Educational explainer animation for math, equation derivations, algorithms, data stories and 3D surfaces, rendered scene by scene from code. TR: matematik animasyonu, denklem türetme, algoritma görselleştirme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Math explainer animation

Produce an educational animation (equation derivation, algorithm walkthrough, data story, architecture build-up, 3D surface) as code, one independently rendered scene at a time, using Manim Community Edition.

## When to use
- The user wants an animated explanation of a concept, proof, algorithm, paper, metric or system with geometric or mathematical content.
- Something unfolds in order ("first X, then Y, then Z") or changes spatially or over time.

## When not to use
- A single labeled diagram that should be studied statically (circuit, anatomy, dense table): make a static figure.
- HTML or browser-composited video, screen-recording edits, captions on footage: use the matching video skill.

## Requirements
- Python 3.10+, Manim CE 0.20+ (`pip install manim`), a LaTeX distribution (`mactex-no-gui` on macOS, `texlive-full` on Linux), ffmpeg. Check with `bash scripts/setup.sh`.
- Optional narration: local TTS first (see the audio-speech-mixing skill); hosted TTS only with the user's key and approval.

## Creative standard
- Before code, decide the narrative arc: which misconception is corrected, what the "aha" moment is, what takes the viewer from confusion to understanding.
- Geometry before algebra: show the shape, then the equation, so the equation feels earned.
- Opacity layering directs attention: primary 1.0, context 0.4, structure (axes, grids) 0.15.
- Breathing room: `self.wait()` after every reveal. One new idea per scene; at most 5 to 6 elements visible at once.
- One visual language: shared palette, type scale and animation speeds across scenes; vary dominant color, layout and entry animation per scene.

## Steps
1. Plan: write `plan.md` (topic, hook, aha moment, audience, length, palette with meanings, arc, scene list with purpose, layout, beats, subtitle, narration). Template and arcs: [references/scene-planning.md](references/scene-planning.md). Decide first whether motion helps: [references/animation-design-thinking.md](references/animation-design-thinking.md). For research papers: [references/paper-explainer.md](references/paper-explainer.md).
2. Write the narration first and mark visual beats; the picture appears slightly before the words that describe it.
3. Code `script.py`: one class per scene, each independently renderable, shared constants at the top (colors, sizes, `MONO` font), `self.camera.background_color` set in every scene, subcaptions on animations, `FadeOut(Group(*self.mobjects))` at the end.
4. Render drafts at low quality: `manim -ql script.py Scene1 Scene2`. Preview a still for layout: `manim -ql -s script.py SceneN`. Re-render only broken scenes. Use `-qm` stills to judge text kerning (480p exaggerates problems).
5. Stitch (all clips must share resolution, fps and codec):
```bash
printf "file 'media/videos/script/480p15/Scene1.mp4'\nfile 'media/videos/script/480p15/Scene2.mp4'\n" > concat.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy final.mp4
```
6. Optional audio: narration per scene, then mux; background music via ffmpeg (see [references/rendering.md](references/rendering.md)).
7. Review the stitched video at 1x against the plan; final render at `-qh`.

## Timing (run_time, then wait)

| Context | run_time | wait after |
|---|---|---|
| Title appears | 1.5 s | 1.0 s |
| Key equation reveal | 2.0 s | 2.0 s |
| Transform or morph | 1.5 s | 1.5 s |
| Supporting label | 0.8 s | 0.5 s |
| FadeOut cleanup | 0.5 s | 0.3 s |
| "Aha" reveal | 2.5 s | 3.0 s |

Duration budget: title card 3 to 5 s, concept intro 10 to 20 s, equation reveal 15 to 25 s, algorithm step 5 to 10 s, data comparison 10 to 15 s, aha moment 15 to 30 s, conclusion 5 to 10 s. Vary tempo: slow build, medium, fast montage, slow close.

## Design defaults
- Palettes (background / primary / secondary / accent): classic dark `#1C1C1C / #58C4DD / #83C167 / #FFFF00`; warm academic `#2D2B55 / #FF6B6B / #FFD93D / #6BCB77`; neon tech `#0A0A0A / #00F5FF / #FF00FF / #39FF14`; monochrome `#1A1A2E / #EAEAEA / #888888 / #FFFFFF`. A color keeps its meaning for the whole video.
- Type scale: title 48, heading 36, body 30, label 24, caption 20; never below 18.
- Use a monospace font for all `Text` (`MONO = "Menlo"`; fallbacks Courier New, DejaVu Sans Mono). Pango renders proportional fonts with broken kerning at all sizes; math goes through `MathTex`, which uses LaTeX.
- Keep `buff >= 0.5` for `to_edge`, text width inside the frame, and 15 percent of the frame empty.
- Modes and where to look: equations [references/equations.md](references/equations.md); graphs, data, algorithms [references/graphs-and-data.md](references/graphs-and-data.md); 3D surfaces and camera [references/camera-and-3d.md](references/camera-and-3d.md); updaters [references/updaters-and-trackers.md](references/updaters-and-trackers.md); annotations [references/decorations.md](references/decorations.md); shapes and text [references/mobjects.md](references/mobjects.md); animations and rate functions [references/animations.md](references/animations.md); design rules [references/visual-design.md](references/visual-design.md).

## Verification
- Run the checklists in [references/production-quality.md](references/production-quality.md) (pre-code, pre-render, post-render).
- Evidence: every scene renders without errors at `-ql`; a still per scene was inspected; the stitched file plays with no black frames; every label stays on screen long enough to read.

## Pitfalls
- Missing raw strings for LaTeX: write `MathTex(r"\frac{1}{2}")`.
- `VGroup` with `Text` raises TypeError on Manim CE 0.20+: use `Group` for mixed content, and `Group(*self.mobjects)` for fade-outs.
- After `Transform(A, B)` the object on screen is `A`; use `ReplacementTransform` to continue with `B`.
- Animating an object that was never added; two animations on the same object in one `play`; an updater fighting an animation (suspend updating first).
- Writing new text on top of old text instead of transforming or fading it.
- Everything animated at once, identical pacing in every scene, equations without visual meaning, skipping the "why".
- Details and fixes: [references/troubleshooting.md](references/troubleshooting.md).

## References
All files under `references/` are linked above; load only the one the current scene needs.
