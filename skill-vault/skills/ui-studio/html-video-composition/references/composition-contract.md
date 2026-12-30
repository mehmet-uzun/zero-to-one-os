# Composition contract

## Two root forms (not interchangeable)
- **Standalone** (top-level `index.html`): the root `<div data-composition-id="...">` sits directly in `<body>`, no `<template>`. Wrapping it hides all content (`standalone_composition_wrapped_in_template`).
- **Sub-composition** (loaded by `data-composition-src`): the whole file body is a `<template>`. The loader clones only the template contents into the host slot and discards everything else, including `<head>`. So `<style>`, `<script>` and custom-element registrations must be inside the template. Style the root by `#root` (never by a class: `subcomposition_root_styled_by_class`), and size it `width/height: 100%` or `inset: 0`, never hardcoded pixels.
- Host slot id, inner root `data-composition-id` and the `window.__timelines["<id>"]` key must be identical. A mismatch logs `Sub-composition timelines not registered after 45000ms` per slot and renders static frames.
- Do not `master.add(child)` a sub-timeline into the host; the runtime nests registered children. A sub-composition timeline cannot reach host-root elements.

Minimal standalone skeleton:

```html
<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
  body { margin:0; background:#0b0f14; color:#fff; font-family: Inter, system-ui, sans-serif; }
  #root { position:relative; width:100%; height:100%; overflow:hidden; }
  .clip { position:absolute; inset:0; display:grid; place-items:center; }
</style></head>
<body>
  <div id="root" data-composition-id="main" data-start="0" data-width="1920" data-height="1080" data-duration="5">
    <section id="title-card" class="clip" data-start="0" data-duration="5"><h1 id="title">Hello</h1></section>
  </div>
  <script>
    const tl = gsap.timeline({ paused: true });
    tl.from("#title", { y: 48, opacity: 0, duration: 0.6, ease: "power3.out" }, 0.2);
    window.__timelines["main"] = tl;
  </script>
</body></html>
```

Pin the animation library version and prefer a locally shipped copy for offline or locked-down renders. Only the bundled families resolve by name (Inter, Montserrat, Outfit, Nunito, Oswald, League Gothic, Archivo Black, Space Mono, IBM Plex Mono, JetBrains Mono, EB Garamond, Playfair Display, Source Code Pro, Noto Sans JP, Roboto, Open Sans, Lato, Poppins; common system fonts are swapped for the nearest of these). Any other family needs `@font-face` in the file that uses it, to `url('assets/fonts/x.woff2')` or `local('Exact Name')` (`font_family_without_font_face`). Asset paths are root-relative (`assets/...`), in sub-compositions too. `npx hyperframes docs compositions`, `docs data-attributes` and `docs troubleshooting` print the full upstream reference offline.

## Root attributes
| Attribute | Meaning |
|---|---|
| `data-composition-id` | Unique id; equals the timeline registry key |
| `data-width` / `data-height` | Canvas pixels: `1920x1080`, `1080x1920`, `1080x1080`. The runtime stamps them on the root; never hardcode pixels on `#root` |
| `data-duration` | Render length in seconds. Read once at compile time; a script or `--variables` cannot change it. Not the timeline length: a longer timeline is cut off, a shorter one holds its last frame. Optional when a duration can be inferred (GSAP timeline, finite CSS or WAAPI animation, Lottie, timed clips); required for Three.js and for unbounded animations (`root_composition_missing_duration_source`) |
| `data-fps` | Optional hint; CLI flags override |
| `data-composition-variables` | JSON array of declarations on `<html>` |
| `data-root="true"` | Names the root explicitly when compositions nest |
| `data-no-timeline` | A still composition with no timeline to wait for; without it a timeline-less root or host makes every render wait 45 s (`missing_data_no_timeline`) and a 3 s+ still fails or warns `sweep_static` |

## Clip attributes
`data-start` is what makes an element timed; the runtime drives its visibility. `class="clip"` is a convention (gives the scene its full-frame box, Studio edit hint; lint warns without it); omit it on `<video>` and `<audio>`. A clip nested inside another timed element counts its `data-start` from the composition, not from that element, and shows only while that element shows (`nested_clip_never_visible` when the windows miss).

| Attribute | Rule |
|---|---|
| `id` | Required on `<video>`/`<audio>` (`media_missing_id`; an id-less audio is never mixed, the render is silent); recommended elsewhere |
| `data-start` | Seconds, or a clip reference (see below) |
| `data-duration` | Required for `div` and sub-composition hosts. `img` defaults to 3 s; video and audio default to the source length (an authored shorter value is a trim). No resolvable duration means it stays visible until the end |
| `data-track-index` | Studio display lane only; the render never reads it; clips on one track may overlap; layering is CSS `z-index`. Two overlapping audio on one index warn (`duplicate_audio_track`) |
| `data-media-start` | Offset into the source media, seconds |
| `data-volume` | Static gain, default 1 (0 dB), up to 3.98 (+12 dB). Envelopes and ducking use the automation lane |
| `data-fade-in` / `data-fade-out` | Edge fades in seconds on audio and video |
| `data-playback-rate` | Constant rate 0.1 to 10 |
| `data-has-audio` | `"true"` on a `<video>` that keeps its own sound; a timed `<video>` with neither this nor `muted` fails lint (`video_missing_muted`) |
| `data-track-kind` | `graphics` or `captions` on scene and overlay hosts (video and audio kinds come from the tag) |
| `data-link` / `data-sync-origin` | A muted `<video>` and an `<audio>` of the same file edited as one (see Linked clips) |
| `data-hidden` | Hides the element in preview and render; reversible |

The visibility window is half open, `[start, start + duration)`. Back-to-back clips (`b.start === a.start + a.duration`) never overlap by a frame. End an animation slightly before the end of its window.

Direct root children with `data-start` get automatic layout (absolute, top-left, 100% size when unsized). Untimed elements get none: an untimed full-bleed background needs `position:absolute; inset:0`, or it collapses to 0 px.

### Relative start
`data-start="intro"` (when `intro` ends), `"intro + 2"`, `"intro - 0.5"` (overlap for a crossfade). Spaces around the operator are required: `intro-0.5` is parsed as an element id and silently resolves to 0. Unresolved references, cycles, and targets with no resolvable duration (lands on the target's start) all fail silently. Lookup is document wide, so keep ids unique. Keep chains to 3-4 levels, and snapshot reference-timed compositions.

### Sub-composition host attributes
`data-composition-id` (match the file), `data-composition-src` (path), `data-width`/`data-height` (optional), `data-variable-values` (per-instance JSON), `data-var-src` and `data-var-text` (bind `src` or text to a variable id, authored value is the fallback).

The host `data-duration` is the slot's visible window and wins over the internal timeline length: a shorter internal timeline holds its last frame; a host shorter than the composition blanks when it ends (`subcomposition_blanks_before_host`). Prefer `gsap.fromTo()` over `gsap.from()` inside sub-compositions so seek-back replays cleanly.

## Architecture
Monolithic (inline sections) for short pieces; modular for scenes: thin `index.html` of timed host slots, continuous audio at the root on a high track index (for example 10), near-empty root timeline, all scene animation inside sub-compositions. Archetypes:
- **Content scene**: one file, its DOM, scoped CSS, timeline.
- **Host media driven by the main timeline**: put the `<video>` as a root sibling over the scene frame and author its motion on the main timeline at global time (scene-local time plus slot `data-start`). Media nested inside a sub-composition also works; it is simply driven by that sub-composition's timeline.
- **Merged scenes** that share state (a growing chat, a persistent headline): one sub-composition with internal phase divs.
- **Audio at root, reactive visual inside**: the visual samples a pre-baked curve as a function of timeline time, never of `audio.currentTime`.
- Naming: file `compositions/<scene-id>.html`; element ids inside a scene prefixed with the scene id; host `id` `el-<short>`.

Full-frame shared motion: a shared background layer that is not a clip (own `position:absolute; inset:0`, animated by the timeline) plus transparent timed content layers. On the layered-composite path (HDR or shader transitions) put fills on a full-bleed child, not the root.

## Variables
Declare on `<html>`: `[{"id":"title","type":"string","label":"Title","default":"Hello"}]`. Types: `string`, `number`, `color`, `boolean`, `enum` (needs `options`). Scalars also become `--{id}` CSS custom properties on the root. Prefer declarative `data-var-src`/`data-var-text`; for logic read `window.__hyperframes.getVariables()` once at init. Render overrides: `--variables '{"title":"Q4"}'` or `--variables-file`; add `--strict-variables` in CI. Two JSON shapes: declarations are an array, values are an object keyed by id. Media with audio keeps a real fallback `src`. A scene or block file declares its own variables on its own `<html>` (or root), and they stay inside each mount; Studio's Variables panel and batch renders set only the root's variables, so a block varies through its host's `data-variable-values`. Declaring palette and fonts as root variables (`var(--color-accent)`) makes the video re-brandable from Studio.

## Media
- `<video>`/`<audio>` seek and decode at any nesting depth. A video with sound keeps it on the `<video>` (`data-has-audio="true"`, no `muted`); use a separate `<audio>` for music, voiceover, replacement audio, J/L cuts and audio detached in Studio; silent footage and b-roll are `muted playsinline`. Never call `play`, `pause` or seek; never add `crossorigin`; never animate a timed media element's own size (animate an untimed wrapper).
- A `<video data-start>` inside a plain element that also has `data-start` breaks (`video_nested_in_timed_element`): time the wrapper or the video, not both. Sub-composition hosts are exempt; their media uses scene-local `data-start`.
- Render decodes through `ffmpeg`, so HEVC sources render; preview proxies browser-hostile codecs. Footage with keyframes more than about 1 s apart freezes on seek: re-encode with `-g <fps>`.
- Grades, grain, blur and vignettes on footage go through `npx hyperframes media-treatment`, never CSS filters on the media.

### Linked clips
Detaching audio in Studio writes a muted `<video>` and an `<audio>` of the same file sharing `data-link` and `data-sync-origin`; Studio moves, trims, splits and deletes them as one. Prefer one `<video data-has-audio="true">`; link only when the sound needs its own track, volume or effects. Every member keeps the same `data-start`, `data-duration`, `data-media-start` and `data-playback-rate`; retime them together (`linked_clips_out_of_sync`). Unlink by removing `data-link` from every member (`linked_clip_orphan`).

## Determinism
Banned for visual state: `Date.now()`, `performance.now()`, unseeded `Math.random()` (use a seeded PRNG such as mulberry32), render-time network fetches, timers, hover, scroll, pointer or focus state, `repeat: -1` (finite repeats only: `Math.max(0, Math.floor(duration / cycle) - 1)`; `ceil` overshoots), `tl.play()` for render-critical motion (only a composition's root timeline is paused; nested timelines are driven by the runtime), empty tweens used to set duration, two timelines writing the same property on the same element, CSS `transition` on animated elements, and tween-time DOM measurement (`getBoundingClientRect`) in multi-scene builds: precompute layout constants. Never tween a `.clip` (`gsap_animates_clip_element`). `filter`, `clipPath`, `strokeDashoffset` are legitimate targets; prefer transforms and opacity for speed. Every frame is a pure function of time: the same property that makes re-renders identical also lets frames split across workers and be pulled as single stills.

Build the timeline at page load or inside `document.fonts.ready`; register it (assign the key) only after the build finishes, at the end of the callback, after all tweens exist (`gsap_timeline_registered_before_async_build`).

## Layout and text
- Fixed root frame size; scene containers fill it; use padding, flex, grid and `max-width`.
- No `<br>` in body text (forced breaks double-break when text already wraps); short display titles may break per word.
- Dynamic text fits with `window.__hyperframes.fitTextFontSize(text, {maxWidth, fontFamily, fontWeight})`. Measure without reflow via `window.__hyperframes.pretext.prepare(text, font)` then `layout(prepared, maxWidth, lineHeight)`.
- Transformed elements must be block-level and sized; `transform` is a no-op on an inline span and a 0 px element shows nothing.
- Pulsing or overshooting decoratives need clearance at peak size and must not straddle an `overflow:hidden` edge.
- Escape hatches for `check`, narrowest first: `data-layout-bleed` (one intentional text crop), `data-layout-allow-overlap` (marked block only), `data-layout-allow-occlusion`, `data-layout-allow-caption-zone`, `data-layout-allow-overflow` (silences more than overflow; inherited by the subtree), `data-layout-ignore`. Verify with a snapshot before silencing.

## Tailwind
`init --tailwind` uses the pinned v4 browser runtime (renders wait for `window.__tailwindReady` before frame 0): `@theme` and `@utility` in a `text/tailwindcss` block, no `tailwind.config.js`, no `@config`, `@plugin` or v3 `@tailwind` directives, no unpinned CDN. Write complete class tokens in the HTML; never build a render-critical class name at seek time, vary items through CSS variables. For offline or locked renders compile Tailwind to CSS and ship the stylesheet. Keep timing in the timeline, not in utility classes.
