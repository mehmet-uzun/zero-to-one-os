---
name: html-video-composition
description: "Write or edit a deterministic HTML/CSS/JS video composition: data-* timing, seek-safe timeline, keyframes, scene transitions, lint/check/preview, approved render. TR: HTML'den video, anahtar kare, sahne geçişi, render."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# HTML video composition

A composition is an HTML file whose DOM declares timing with `data-*` attributes, whose animation runtime is seekable, and whose media playback is owned by the render framework. Every frame must be a pure function of time, so renders are repeatable, splittable across workers, and reviewable as stills.

## When to use
- Authoring or editing an HTML/CSS/JS composition that renders to video: title cards, explainers, UI-heavy product videos, overlays, captions, data motion.
- Cutting, trimming, retiming or reordering media inside such a composition; zoom, pan, camera moves; scene transitions; mixing placed audio tracks.
- Diagnosing a failed lint, check or render of such a project.

## When not to use
- Choosing the route, writing the story, or sourcing media: use `video-preproduction`.
- A full multi-scene build from a brief with parallel workers: use the `video-production-pipeline` workflow, which calls this skill per scene.
- Interactive slide decks (a navigable deck is not a rendered video).
- Component-based React video frameworks, unless the user asks for one (see the note in [references/creative-and-studio.md](references/creative-and-studio.md)).

## Steps
0. **Environment first.** Export `HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 HYPERFRAMES_SKIP_SKILLS=1` before the first CLI command (telemetry is on by default in the CLI, the Studio preview and the media helpers); `npx hyperframes telemetry status` should report it disabled. Under the agent plugin run commands through its launcher ([references/cli-loop.md](references/cli-loop.md), "Install route").
1. **Read state first.** If the message is a question, "hold on", or an idea with no concrete change, answer or propose and touch no file. For a named change, make it. Read existing files and preserve unrelated timing, ids, variables and paths; `npx hyperframes timeline --json` lists tracks and clips without opening every file, and `npx hyperframes history --since mine --who <you>` shows what the person changed since your last turn.
2. **Fix the visual identity.** A design spec wins if present (`frame.md`, then `design.md`, then `DESIGN.md`; frontmatter is normative, prose is context). If none exists and the work is non-trivial, get a palette, one or two font families and 3-5 "do not" rules before writing HTML; generic defaults such as `#333`, `#3b82f6` or a default sans are the tell that this step was skipped. See [references/creative-and-studio.md](references/creative-and-studio.md).
3. **Scaffold or find the move.** `npx hyperframes init <dir>` for a new project (`capture <url> -o <dir> --json` when a website is the subject). Before hand-building a named effect, transition, caption style, chart or card, search the local registry catalog in English: `npx hyperframes catalog --query "<the beat in plain English>" --json` (`--type block|component`, `--tag transition|camera|caption-style`), install with `npx hyperframes add <name> --json` (it prints the mount snippet; `add` needs the network), then run `check`. The default search tier is local; the `--on-device` tier needs a one-time model download, so ask first. Never send search-miss reports or feedback.
4. **Build the hero frame as static HTML/CSS first**, no animation: the layout at the moment the most elements are visible. Containers fill the scene (`width:100%; height:100%; box-sizing:border-box`) and use padding, flex or grid; absolute positioning only for layers and decoratives. Then add motion that animates to and from that state.
5. **Wire timing** with the attribute contract in [references/composition-contract.md](references/composition-contract.md): root id, size and duration; clips with `data-start` and `data-duration`; sub-compositions for scenes; video that keeps its own sound (`data-has-audio="true"`, no `muted`) or silent b-roll with `muted`, and a separate `<audio>` only for music, voiceover, J/L cuts and detached sound.
6. **Register exactly one paused timeline per composition**, keyed by the root `data-composition-id`, built at page load or inside `document.fonts.ready`, and registered only after the build is complete (all tweens added). Details and bans in the contract reference.
7. **Choose motion** from [references/animation.md](references/animation.md) (compose 2-4 atomic rules on one timeline), apply the seam law from [references/motion-doctrine.md](references/motion-doctrine.md) to every scene boundary, and use [references/keyframes.md](references/keyframes.md) for zoom, pan, masks, paths and 3D poses. Cuts, trims, retimes and crossfades use the copyable forms in [references/editing-recipes.md](references/editing-recipes.md).
8. **Mix sound** with [references/audio.md](references/audio.md): effect chains and automation live on the element; carve the music bed under any voice.
9. **Loop**: `npx hyperframes check --json` after the first pass and after structural edits (runtime, layout, motion, contrast, craft; it runs lint itself, so no separate lint step is needed; `lint` alone is the quick structural pass). A lint error switches off the browser audits (`browserSkipped: true`), so `0 samples` is not a clean bill. Craft warnings (`line_unread`, `dead_stretch`, `text_below_floor`, `first_frame_empty`, `film_silent`) are fixed or kept on purpose with a stated reason. Details in [references/cli-loop.md](references/cli-loop.md).
10. **Snapshot and look.** A whole film: `npx hyperframes snapshot --review` (beat sheet, strips across every cut, phone-width sheet). A small edit: `snapshot --at <t1,t2,...>`, `--range START,END` or `--composition <id>` on what changed, and each sub-composition midpoint; read the images. Tiny unstyled text, canvas-sized icons or missing hero elements are render-blocking mount defects.
11. **Preview, then wait.** `npx hyperframes preview --background`, verify the URL returns HTTP 200, hand over `http://localhost:<port>/#project/<name>`, and ask whether to revise or render. Rendering is never automatic.
12. **Render only after approval**: `--quality draft` while iterating, `looks` for the first encode, `delivery` for the final. Then verify the output (duration, streams, a frame, `npx hyperframes audio out.mp4 --json` for sound) as in the Verification section, and stop the preview server. Skip any post-render feedback or rating step the CLI suggests.

## Verification
- `npx hyperframes telemetry status` reports telemetry disabled for the session that ran the commands.
- `npx hyperframes check --json` exits 0 with `ok: true`, `browserSkipped: false` and no error findings (not merely `0 samples`).
- `test -s out.mp4` and `ffprobe -v error -show_format -show_streams out.mp4`: duration equals the root `data-duration`; fps matches the brief; an audio stream exists if sound was expected (`npx hyperframes audio out.mp4 --json` shows where it hits and how loud; it was measured, not heard).
- Read the render summary's second line: `beginframe` capture is the fast path; `screenshot` capture with software GPU on Linux is the slow path.
- One mid-composition frame pulled from the output: `ffmpeg -ss 5 -i out.mp4 -frames:v 1 frame.png`, and look at it.
- Every sub-composition slot has a snapshot showing real content.
- Structural check and visual check are separate: `check` proves nothing is mis-timed or failing to load, snapshots prove what the viewer sees; confirm looks with snapshots, not a trial render.
- Seams verified at cut time minus and plus 0.1 s (see [references/motion-doctrine.md](references/motion-doctrine.md)).
- Preview server stopped: `npx hyperframes preview --stop`.

## Pitfalls
- Centering with CSS `transform: translate(-50%,-50%)` on a node that GSAP also moves (`gsap_css_transform_conflict`); use flex or `inset`, or `fromTo`.
- Tweening `display`, `visibility` or `autoAlpha` on a timed clip, or adding a scene-exit `visibility:hidden`; the framework owns clip visibility. Animate an inner wrapper.
- `crossorigin` on `<video>`/`<audio>`, a video inside another element that also has `data-start`, an `<audio>` without `id` (render is silent), a wrapped standalone root in `<template>`, `<style>` or `<script>` outside the `<template>` of a sub-composition.
- Timeline key not equal to the root `data-composition-id`; timeline registered before its async build finished; `repeat: -1` (finite repeats only, `Math.max(0, Math.floor(duration / cycle) - 1)`); `Date.now()`, `performance.now()`, unseeded `Math.random()`, timers, network fetches, hover or scroll state.
- A timed `<video>` with neither `data-has-audio="true"` nor `muted` (`video_missing_muted`); a family outside the bundled fonts without `@font-face`; CSS filters standing in for grades, grain, blur or vignettes on footage (use `npx hyperframes media-treatment`).
- A clip whose resolved end state lands exactly on `data-duration`: the visibility window is half open, so its last frame is never drawn.
- Relative `data-start` references fail silently to 0 (missing spaces around the operator, typo, cycle): snapshot reference-timed clips.
- Darkening, blurring or covering the picture so text on top becomes legible, or adding decoration, labels and scaffolding with no job (see the restraint rules in [references/creative-and-studio.md](references/creative-and-studio.md)).
- Idle sine "breathing" to fill time, crossfades between scenes, and animating `width`, `height`, `top` or `left`.
- Telemetry is on by default: exporting the opt-out after the first command leaves that call reported. Never run `feedback`, `events`, `feedback --search-miss` or `--file-issue` (public), and never let `init` or `skills update` refresh global skills (`HYPERFRAMES_SKIP_SKILLS=1`; `--skip-skills` is ignored). Under the plugin install, `skills update`, `skills check` and `npx skills add` are off limits; the plugin manager owns updates.
- `npx hyperframes browser ensure` and `browser path` may download a browser; a read-only preflight is `npx hyperframes doctor --json` (always exits 0, gate on `.ok`).
- Pinned CLI drifts: check with `npx hyperframes@latest upgrade --project . --check`, bump only with a passing `check`, and name old and new versions in the summary.

## Requirements
- Node.js 22 or newer, `ffmpeg`, a headless Chromium (`npx hyperframes browser ensure` downloads one: an install, ask first), and the CLI run with a pinned version (`npx hyperframes@<x.y.z> ...`; the scaffold pins it in `package.json`). No paid service is required.
- Install route: the versioned agent plugin `hyperframes@hyperframes` in user scope with a pinned version and the telemetry opt-outs set; its launcher pins the CLI to the plugin version. Installing it is the user's step (details in [references/cli-loop.md](references/cli-loop.md)).
- Media, local first: voiceover with `npx hyperframes tts` (Kokoro on the device; Python 3.10+ with `kokoro-onnx` and `soundfile`), word timings with `npx hyperframes transcribe` (local Parakeet or whisper), assets with `npx hyperframes media-use resolve --local-only`. Hosted voices, voice cloning, music catalogs and generated video need an account, a key and money: optional, only with explicit approval.
- Optional: `@hyperframes/core` in the project and Node for `scripts/carve.mjs`; Python 3.9+ with `numpy` for `scripts/extract-audio-data.py`; a local semantic catalog search model (a one-time download of about 33 MB, ask first); read-only access to a design tool; cloud rendering (accounts, cost, uploads).
- Optional lint-on-edit hook (not active by default: library skills are read, not registered). `scripts/lint-on-edit.py` is a `PostToolUse` hook for `Edit|Write`: after a composition HTML file inside a project that has `hyperframes.json` is edited, it runs the locally installed CLI (`npx --no-install hyperframes lint --json`, up to 25 s, so it is slower than the usual 500 ms hook budget), fails open, never touches the network (it forces the CLI telemetry off for the call), and reports lint errors back to the agent. To enable it, copy the script into the project and register it in the project's own `.claude/settings.json` hooks with a 30 s timeout. Test: `echo '{"tool_input":{"file_path":"none.html"}}' | python3 scripts/lint-on-edit.py` prints nothing and exits 0.

## References
- [references/composition-contract.md](references/composition-contract.md): roots, clips, attributes, sub-compositions, variables, media, determinism, layout.
- [references/editing-recipes.md](references/editing-recipes.md): cut, trim, split, reorder, speed, crossfade, fades, add and swap media.
- [references/keyframes.md](references/keyframes.md): pose contract, mechanisms, proof tools.
- [references/animation.md](references/animation.md): atomic rules, blueprints, runtimes, animation-map audit.
- [references/motion-doctrine.md](references/motion-doctrine.md): vector law, cut-the-curve catalog, seam gate.
- [references/audio.md](references/audio.md): effect chains, automation, carve, submix bus.
- [references/cli-loop.md](references/cli-loop.md): telemetry opt-outs, install route and upstream skill map, commands, registry, check, snapshot, preview, render, local media commands, history.
- [references/creative-and-studio.md](references/creative-and-studio.md): design spec, video-scale rules, Studio layout, safe zones, optional design-tool import.
