# Animation

Default: compose 2-4 atomic rules on one paused timeline. Load a scene blueprint only when a pre-designed multi-phase shape clearly saves time.

## The contract every recipe assumes
- ONE paused timeline per composition, registered in `window.__timelines`; never autoplay, never a second timeline.
- Seek-safe both directions: `fromTo` with explicit from-states (`immediateRender: false` when re-owning a target), absolute values, never relative `+=` tweens; state is a pure function of timeline time, with no mutable trackers.
- Deterministic: no `Math.random()`, `Date.now()`; index-derived pseudo-random and baked schedules; finite repeats.
- Animate transforms and paint-only properties; never `width`/`height`/`top`/`left` for layout change (use scale or translate proxies, masks, or an anchored layout-expand pattern).
- Cap group staggers so an arrival reads as one beat (items x stagger <= about 0.5 s).
- No CSS `transition` on animated elements; hint compositors with `will-change: transform` where many tweens run.
- Measure the DOM at build time only in a single-scene composition; in a multi-scene montage later clips may not be laid out, so use authored constants.
- Spatial motion uses transform aliases (`x`, `y`, `scale`, `rotation`); `opacity`, `color`, `backgroundColor`, `borderRadius` are fine for non-spatial tweens.

## Scene transitions
1. Every multi-scene composition uses a transition at each boundary; no unmotivated jump cuts.
2. Every scene element enters through an entrance tween (use `fromTo`).
3. Transition is exit: no exit animation in a scene except the final scene, which may fade out. Outgoing content must be fully visible when the transition starts, and outgoing and incoming animate at the same time T so the motion is the handoff.
4. Pick one primary transition for 60-70% of boundaries plus one or two accents; never a different one per scene. Energy guide: calm (0.5-0.8 s, blur crossfade, focus pull, `sine.inOut`); medium (0.3-0.5 s, push slide, staggered blocks, `power2`/`power3`); high (0.15-0.3 s, zoom through, overexposure, `power4`/`expo`).
5. Do not mix CSS and shader transitions in one composition. Shader transitions and HDR move fills off the root onto a child.
6. The velocity-matched seam catalog and the vector law in [motion-doctrine.md](motion-doctrine.md) take priority over generic transition advice.

## Choosing a runtime
GSAP for about 95% of work (timeline orchestration, transforms, easing, stagger; `npx hyperframes docs gsap` prints the offline reference). Lottie or dotLottie for assets with their own baked timeline, including character rigs: `autoplay: false`, always set `loop`, push the instance to `window.__hfLottie`. Anime.js v4 for existing anime code: `autoplay: false`, push to `window.__hfAnime`, seed with `anime.createSeededRandom`. CSS keyframes for simple repeated motifs (finite iterations, `animation-fill-mode: both`). Web Animations for native keyframes (`fill: "both"`, then `pause()`; times are document time, so use `delay`). Three.js, WebGPU, p5 and canvas draw from `e.detail.time` in an `hf-seek` listener (async work through `e.detail.waitUntil(promise)`, called synchronously) and need `data-duration` on the root; heavy setup registers a `window.__hf.buildReady["<key>"]` promise; no `requestAnimationFrame` loop or timer as the clock. Charts and map overlays are driven from a GSAP tween's `onUpdate`, not the library's own transitions. Multiple runtimes can coexist if each registers its instances so they all seek in one pass. Use at least 3 different eases per scene, chosen by role (arrivals on a long-tailed ease-out, camera moves both ways, exits accelerating); vary entrance direction.

## Atomic motion rules (menu)
Text and typography: scrambled 3D character flip, vertical spring ticker, count-up with growing scale, discrete text sequence (typos, backspace), keyword glow synced to word timestamps, stacked depth layers, context-sensitive cursor, content-driven sequencing (window = chars x char speed + hold), kinetic beat slam (distinct per-phrase entrances on one shared beat array), gradient sweep through letterforms, chromatic glitch (hash of quantized timeline time, never random).
Data: count-up, growth bars and progress fills (transform only), chart scrub readout.
Camera and space: multi-phase camera, coordinate-target zoom, 3D camera flight, orbit entry, depth-of-field blur, viewport change.
UI and interaction: cursor click ripple, cursor drag, multi-cursor choreography, press-release spring, physics press reaction, card morph anchor, theme crossfade morph, scale-swap transition, particle burst, SVG path draw, SVG icon enrichment.
Compose by naming the trigger and picking two to four; write the recipe into the scene timeline.

## Scene blueprints (menu)
Time-coded shot templates with slots and one named signature move: kinetic type beats, typewriter reveal, spatial pan stations, camera journey, zoom-out workspace reveal, constellation hub, grid card assemble, logo assemble lockup, cursor UI demo, device surface showcase, prompt type-submit-generate, agent progress theater, panel edit live sync, transcript scroll artifact reveal, dataviz count-up, title card reveal, comparison split, overwhelm surround, ticker takeover, fixed anchor cycle, video-text pivot, CTA morph press. Instantiate the shape and fill the slots; do not read them speculatively.

## Techniques worth using in most compositions
SVG path drawing (`strokeDashoffset` from `getTotalLength()`), procedural canvas art driven by timeline time, CSS 3D transforms with a perspective parent, per-word kinetic typography, character typing, variable-font axis animation, motion-path travel, clip-path reveal masks, fragment-shader art through a uniform. Heavier: capturing live DOM as a GPU texture for device mockups, liquid glass or portals; the texture must be recaptured every frame for animated content (the usual cause of a "dead screen").

## Motion blur
Blur is a shutter smear, correct only when the subject crosses enough of the frame (more than about one element-width per frame). Do not blur slow travel, fades, text meant to be read, parallax drift, or whole containers. Blur one to three snap beats (a slam, a whip, a spin, a scale punch). Two routes: an in-page component that blends sampled copies along the trajectory (visible in preview, marks elements with `data-hf-motion-blur`), or a render-time engine option that integrates sub-frame samples of the whole frame (invisible in preview). Never blur and fade in one tween on one element, and wrap a `<video>` before blurring it.

## Animation-map audit
Run on new compositions and after significant choreography changes (skip on color or one-duration edits). No `animation-map.mjs` helper ships with the CLI or the plugin; get the same facts from the CLI and, where needed, by sampling:
- `npx hyperframes keyframes --json [--selector '#id'] [--runtime all]` lists every tween's property, time, value and ease; `check --json` reports `dead_stretch` (over 3 s with nothing changing) and `sweep_static`.
- For what remains, sample `window.__timelines[id].getChildren()` and element boxes in a headless page: an ASCII Gantt, stagger intervals, dead zones (over 1 s without animation: hold or missing entrance?), element lifecycles, and flags (`offscreen`, `collision`, `invisible`, `paced-fast` under 0.2 s, `paced-slow` over 2 s). Fix or justify every flag.

## Dynamic and reactive visuals
Audio-reactive motion needs pre-extracted data sampled per frame inside the timeline with a loop of `tl.call(draw, [], f / fps)`; a single long tween does not react. See [audio.md](audio.md) for the extraction script and mapping.
