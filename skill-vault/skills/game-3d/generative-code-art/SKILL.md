---
name: generative-code-art
description: "Deterministic, model-free art made with code: seeded generative sketches, flow fields, particles, shaders, art poster PNG/PDF, photo to pixel art with retro palettes. Kodla üretken sanat, algoritmik desen, akış alanı, sanat posteri, piksel sanat."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Generative code art

Make visual art with deterministic code and no image model: every piece starts from a short aesthetic or algorithmic manifesto, carries the request's concept as a quiet reference inside its parameters, and ships as a reproducible artifact (a seeded browser sketch, a Python-drawn art poster, or palette-quantized pixel art), so the same seed and settings always give the same output.

## When to use

- Generative or algorithmic art and creative coding: flow fields, particle systems, noise landscapes, attractors, L-systems, circle packing, reaction-diffusion, shaders, 3D WebGL scenes, kinetic typography, audio-reactive or data-driven art.
- An explorable piece with seed navigation and parameter sliders, or a series of seed variations.
- Frame-exact export of a sketch to PNG, GIF, MP4 or SVG (pen-plotter vector included).
- A single-page art poster or art print as PNG/PDF, built from shapes, patterns and minimal type; a multi-page "book" on request.
- Turning a photo or a rendered image into retro pixel art with an era palette, optionally as a looping MP4/GIF scene.

## When not to use

- Photoreal or illustrative images from a text prompt (needs an image model): `image-generate-edit`, or `local-diffusion-workflows` for a local GPU.
- Banners, social posts, thumbnails, link-share images with headline and CTA at platform sizes: `banner-social-graphics`. Logos and icon sets: `logo-icon-identity`. Article illustrations and infographics: `article-visuals`.
- Charts and dashboards whose job is reading numbers accurately: the data visualization methods (data art is fine here, a chart standard is not).
- Editing footage or narrated explainer video: the video methods.
- Copying an existing artwork or a specific living artist's recognizable style: decline the copy and offer an original direction.

## Requirements

- Sketch (path A): a modern browser; p5.js 1.11.3 loads from cdnjs, nothing to install. Optional, only for headless export: Node.js 18+ with `npm install puppeteer` (downloads a headless browser) and ffmpeg.
- Poster (path B): Python 3.9+ and Pillow (`python3 -m pip install Pillow`). 15 OFL-licensed fonts ship in `fonts/`.
- Pixel art (path C): Python 3.9+ and Pillow; ffmpeg/ffprobe only for video and GIF.
- No paid service, API key or model. `bash scripts/check_deps.sh` reports what is installed (read-only).

Commands below run from this skill's folder.

## Steps

1. **Pick the path.**

   | Request | Path | Output |
   |---|---|---|
   | generative, interactive, animated, 3D or shader piece; seed variations; "sketch" | A. Sketch | one self-contained HTML (+ PNG, GIF, MP4, SVG) |
   | static art poster, art print, cover-like art piece, "PNG/PDF art" | B. Poster | manifesto .md + PNG and/or PDF |
   | photo or image to retro pixels, era palette, pixel scene loop | C. Pixel | PNG (+ MP4, GIF) |

   Mixed requests combine paths: an animated poster is A at poster size; a pixel-art poster is C, then B for layout and type.

2. **Write the manifesto first** (A and B). Name the movement in 1-2 words, then 4-6 short paragraphs: for A, how the idea lives in computation (process, noise and randomness, particle and field behavior, evolution over time, parametric variation); for B, space and form, color and material, scale and rhythm, composition and hierarchy. Each aspect once; specific direction with room for interpretation; a concrete craft bar (every parameter tuned, every alignment checked). Save as `<slug>-manifesto.md` next to the output. Template and examples: [references/manifesto.md](references/manifesto.md).

3. **Deduce the conceptual seed.** Take one specific, niche thread from the request and embed it in counts, ratios, periods, palette or motion rules, never as a literal illustration or caption. Someone who knows the subject should feel it; others see a strong abstract piece. Append the mapping (concept -> parameter, 2-4 bullets) to the manifesto. Only when the user asks for experimental output, run one divergence strategy first (conceptual blending, SCAMPER, distance association).

4. **Path A: design the sketch.** Map the concept to decisions:
   - Mode: generative still, animation, interactive, 3D/WebGL, shader, image processing, audio-reactive, kinetic type, data art.
   - Canvas 1920x1080, 1080x1920, 1080x1080 or a print size; P2D or WEBGL; 60 fps interactive, 30 fps ambient, `noLoop()` for stills.
   - Palette of 3-7 designed colors in one object; background textured, gradient or layered, never a flat `background(0)` or `background(255)`. Stroke vocabulary: thin 0.5, structure 1-2, emphasis 3-5. Motion tiers: primary 1x, secondary 0.3x, ambient 0.1x.
   - Parameters emerge from the algorithm: quantities, scales, rates, thresholds, ratios. Each must change how the system behaves ("turbulence" as noise octaves), not only how it looks (a radius-only "size" slider is shallow).
   - At least one invented element: a custom palette, a novel noise combination, a particle behavior, an interaction or a compositional device the user did not ask for.
   - Template: explorable piece -> [templates/viewer.html](templates/viewer.html); animation, video or a simple piece -> [templates/sketch.html](templates/sketch.html).

5. **Path A: code it.**
   - Read the chosen template first. Keep its fixed parts (seed navigation, parameter panel, URL state, `?capture=1` mode, key bindings); replace CONFIG, parameters, palette and the algorithm.
   - One self-contained HTML file, code inline, p5.js from CDN; order: config, palette, state, preload, setup, draw, helpers, classes, events.
   - Determinism: `randomSeed(seed)` and `noiseSeed(seed)` on every (re)generation; all visual randomness through `random()`/`noise()`; `Math.random()` only to pick a new seed, which is then shown; time from the frame index, never `millis()`, for anything exported.
   - Every frame repaints every pixel and sets every style it uses: p5 keeps fill, stroke, weight and blend mode between frames, and frame 1 starts from defaults. Reset `blendMode(BLEND)` after special passes.
   - `p5.disableFriendlyErrors = true`, `pixelDensity(1)`, layers via `createGraphics()` created once.
   - Keys: `s` PNG, `g` GIF, space pause, `r` new seed (shown), `d` debug overlay.
   - Vocabulary: [references/p5-techniques.md](references/p5-techniques.md), [references/color.md](references/color.md), [references/motion-and-interaction.md](references/motion-and-interaction.md), [references/webgl-shaders.md](references/webgl-shaders.md), [references/typography.md](references/typography.md), [references/performance.md](references/performance.md).

6. **Path A: preview and export.** Open the HTML in a browser; when it loads local fonts or images, serve the folder: `bash scripts/serve.sh 8080 <dir>` (127.0.0.1 only).

   | Output | How |
   |---|---|
   | PNG | `s` key or the viewer's Download PNG |
   | high-res still | `node scripts/export-frames.js piece.html --frames 1 --query "capture=1&seed=42" --output out/` |
   | MP4 (+ GIF) | `bash scripts/render.sh piece.html out.mp4 --duration 10 --fps 30 --query capture=1 [--gif out.gif]` |
   | GIF in browser | `g` key (`saveGif`) |
   | SVG | p5.js-svg 1.6.0 renderer (p5 1.x, vector operations only) |
   | seed series | one headless run per `--query seed=N` |

   Headless capture needs `noLoop()` and `window._p5Ready = true` in setup (both templates do this under `?capture=1`): frame 1 is the frame setup drew, each further frame is exactly one `redraw()`. Details, ffmpeg recipes, multi-scene video, tiling and hash-seeded platforms: [references/export.md](references/export.md).

7. **Path B: plan and draw the poster.** Size and dpi (for example 3600x4800 px = 12x16 in at 300 dpi), margin at least 6% of the short side, a grid, 2-5 colors, 2-3 fonts from `fonts/` with distinct roles. Copy [templates/poster.py](templates/poster.py) and replace `draw()`; all randomness from `p.rng`.
   - Visual language: systematic observation of something intangible: dense accumulation of marks, repetition, layered patterns, perfect shapes; sparse clinical labels and reference markers; one or two quiet phrases; a limited, intentional palette. Text is minimal, mostly thin, part of the composition.
   - Run `python3 my_poster.py --out out/plate --seed 7 --debug`. The layout check must report 0 problems: nothing outside the margin, no overlapping or crowded text (`gap`), nothing off canvas.
   - Refinement pass: add nothing new. Tighten spacing, alignment, weights and color relations of what exists, then re-run the check.
   - More pages on request: distinct variations of the same philosophy, one PDF (`p.new_page()`, `p.save_pdf()`). Details: [references/poster.md](references/poster.md).

8. **Path C: pixel art.**
   - Style: if the user named an era or look, use the matching preset; otherwise ask once with 4 fitting options (default arcade, nes, gameboy, snes). Ask about a scene only if video is wanted or would clearly help. Never more than two questions.
   - Convert: `python3 scripts/pixel_art.py in.jpg out/pixel.png --preset nes` (override with `--palette PICO_8 --block 6`; `--list` shows presets and palettes). Order: enhance, posterize, downscale by block, quantize with Floyd-Steinberg, upscale to an exact multiple of the block.
   - Animate: `python3 scripts/pixel_art_video.py out/pixel.png out/scene.mp4 --scene night --duration 6 --fps 15 --seed 7 --gif [--seamless]`.
   - Presets, the 28 palettes, scenes and loop behavior: [references/pixel-art.md](references/pixel-art.md).

9. **Deliver** the files with the manifesto (A, B), the seed and parameters or preset, palette and block (C), and the exact command or URL state (`#seed=...`) that reproduces them. Say what was verified and what was not.

## Verification

- Reproducible: the same seed and settings give byte-identical output. Sketch: capture frame 1 twice headless and compare `shasum -a 256`; in the browser the viewer's state link reopens the same image. Poster: run twice, compare. Pixel: rerun with the same arguments.
- Sketch quality: no console errors; at least 30 fps for animation (60 interactive) at the target size; edges, resize and a 10-minute run (stable memory) checked; output matches the manifesto. If it reads as a library example or a default configuration, return to step 2.
- Seamless loop (sketch): the frame after the last equals frame 0 (template: `t = (frame % total) / total` with noise sampled on a circle).
- Video: `python3 scripts/verify_pixel_art.py --video out.mp4 --frames <fps*duration>` (valid stream, exact frame count); dark detail survives encoding (visible content at RGB 10 or above).
- Poster: `report()` prints 0 problems and exits 0; view at 100% and at thumbnail size.
- Pixel: `python3 scripts/verify_pixel_art.py out/pixel.png --block 8 --palette NES` (colors within the palette, count within its size, uniform blocks); adaptive presets use `--max-colors`.
- Bundled scripts: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`.

## Pitfalls

- Unseeded randomness, `Math.random()` in visuals or `millis()`-driven motion: frames cannot be reproduced.
- A frame that does not repaint every pixel or relies on style left over from the previous frame: frame 1 differs from re-renders and seeds stop being reproducible (a gradient drawn in 4 px lines that stops 2 px short of the edge is enough).
- Headless capture without `noLoop()` + `_p5Ready`: timed fallback drops or repeats frames.
- Flat backgrounds, preset palettes used verbatim, ten unrelated effects instead of three that belong together.
- `blendMode` not reset; `createGraphics()`, `createShader()` or `loadFont()` inside `draw()`; `console.log` every frame.
- HSB mode: `fill(255)` is purple; white is `fill(0, 0, 100)`.
- WEBGL: origin at the center (+Y still points down); wrap transforms in `push()`/`pop()`; a blank headless WEBGL canvas needs `--gl swiftshader`.
- `textToPoints()` needs a font loaded with `loadFont()`; local files over file:// fail, serve the folder.
- GIF bands gradients (256 colors): keep GIFs small or use ffmpeg palette generation. H.264 crushes values below about RGB 8 and needs even dimensions (scripts pad).
- SVG renderer: no pixels, filters or blend modes; p5 1.x only; `clear()` each frame when animated.
- Poster: text touching the edge or other text, italic overhang outside the margin, explanatory paragraphs, new elements added in the refinement pass.
- Pixel: sources under about 100 px collapse under large blocks; palette names are case-sensitive; mono presets desaturate on purpose; `--seamless` speeds up very slow drifts in short loops.

## References

- [references/manifesto.md](references/manifesto.md): manifesto template, example movements, conceptual seed, creative standard, divergence strategies.
- [references/p5-techniques.md](references/p5-techniques.md): noise, flow fields, particles, generative structures, shapes, texture, feedback, pixels, composition, addons.
- [references/color.md](references/color.md): color modes, gradients, harmonies, starter palettes, blend modes, backgrounds.
- [references/motion-and-interaction.md](references/motion-and-interaction.md): frame-based time, easing, springs, timelines, scene fades, input, audio.
- [references/webgl-shaders.md](references/webgl-shaders.md): 3D, camera, lighting, geometry, GLSL, framebuffers.
- [references/typography.md](references/typography.md): bundled fonts, poster type rules, p5 text, particle and kinetic type.
- [references/export.md](references/export.md): PNG, headless capture, MP4/GIF recipes, multi-scene video, SVG, tiling, hash-seeded platforms.
- [references/performance.md](references/performance.md): targets, per-pixel budgets, common mistakes, browser differences, leaks.
- [references/poster.md](references/poster.md): poster flow, sizes, visual language, poster_kit API, layout check, refinement, multi-page.
- [references/pixel-art.md](references/pixel-art.md): presets, palettes, scenes, seamless loops, commands, verification.
- Templates: [templates/viewer.html](templates/viewer.html), [templates/sketch.html](templates/sketch.html), [templates/poster.py](templates/poster.py).
- Scripts: `scripts/export-frames.js`, `render.sh`, `serve.sh`, `check_deps.sh`, `poster_kit.py`, `pixel_art.py`, `palettes.py`, `pixel_art_video.py`, `verify_pixel_art.py`; tests in `tests/`.
