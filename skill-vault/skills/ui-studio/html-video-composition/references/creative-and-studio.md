# Creative direction, Studio conventions, optional inputs

## Design spec (brand truth)
Resolve once, first existing wins: `frame.md`, then `design.md`, then `DESIGN.md` (`ls frame.md design.md DESIGN.md 2>/dev/null | head -1`). `frame.md` is lowercase only. Frontmatter (`colors`, `typography`, `spacing`, `components`) is normative: quote exact hex, family and weight, never round or invent. Prose carries intent and constraints. A spec is brand, not layout: strict on hex (including the background and light versus dark), fonts, weight relationships and the do and do-not lists; free on type sizes, spacing, decoration opacity and borders, which must be adapted to video.

No spec and non-trivial work: pick a named direction or ask three questions (mood, light or dark canvas, brand colors or references), then write a minimal `DESIGN.md` with a style paragraph, 3-5 hex values with roles, 1-2 type families and 3-5 "what not to do" items. When autonomous, choose with a stated reason instead of asking. After building, check adherence: every hex appears in the spec palette, fonts and weights match, corner and spacing and depth values follow the spec, no listed anti-pattern is present; without a spec check that one background, foreground and accent hold across all scenes.

A brand from a website: `capture` writes screenshots, the copy (`extracted/visible-text.txt`), images, logos, `extracted/tokens.json` and `extracted/design-styles.json`; look at the screenshots before choosing anything, and take no brand data from a blocked capture. Link blue and status reds or greens are never the accent; the accent is the color that recurs across the most roles. Use the brand's own fonts when the capture shipped them or they are bundled ([composition-contract.md](composition-contract.md)); otherwise ship the family's `.woff2` in `assets/fonts/` with an `@font-face`, or pick the closest bundled family and say so. The upstream frame presets are slide-deck looks: use one only when the person names it, never as the fallback for a film without a brand.

Palette families to draw from when nothing is given: bold or energetic (launches), warm editorial (stories), dark premium (tech, finance, cinema), clean corporate (explainers), nature or earth, neon, pastel, jewel, monochrome. Or derive from OKLCH: pick a hue, build background, foreground and accent at different lightnesses, tint neutrals toward the hue (dead gray reads as undesigned). One accent hue; the same background across scenes.

Lazy defaults to question (each is fine only as a deliberate choice for this content): gradient text, left-edge accent stripes on cards, cyan-on-dark or purple-to-blue gradients, pure `#000`/`#fff`, identical card grids, everything centered with equal weight, the generic fonts every model reaches for. "Interpret the prompt and generate real content": a recipe lists real ingredients, a dashboard has real readouts.

## Video scale (web instincts fail on video)
| Element | Web | Video |
|---|---|---|
| Headlines | 32-48 px | 64-120 px (hero text 60-80% of frame width) |
| Body | 14-16 px | 28-42 px |
| Labels | 12 px | 18-24 px |
| Decorative opacity | 3-8% | 12-25% |
| Borders | 1 px | 2-4 px |
| Padding | 16-32 px | 60-140 px |

A font size under 24 px or a decorative opacity under 10% needs a reason. Typography: 700-900 weight headlines, 300-400 body, serif plus sans rather than two sans, `font-variant-numeric: tabular-nums` on number columns.
- **Density**: choose from the message and format. A produced brand frame needs a background treatment (radial glow, oversized ghost type, color panel, grain, grid), a midground message and foreground accents (dividers, labels, data bars); a lower third or logo sting needs far fewer. Decoration must not become new content, scenes or unrequested claims.
- **Color presence**: muted is fine, flat is not; at least one color that pulls the eye. Accent 15-25% for atmospheric, full saturation for focal elements. On light canvases use bolder borders, stronger rules and texture rather than switching to dark.
- **No full-screen linear gradients on dark backgrounds** (they band under H.264): use a radial gradient, a solid, or solid plus a localized glow.
- **Frame composition**: two focal points minimum; fill the frame; anchor to edges; zone-based layouts over centered stacks; rules and dividers animate well (`scaleX: 0` to `1`).
- **Persistent background layer** per scene (2-5 decorative elements) keeps scenes from feeling empty during staggered entrances. Ambient motion on decoratives must obey the doctrine: no idle wobble loops; if a decorative moves, it is a staged reveal, a camera move or a response to a cause (see [motion-doctrine.md](motion-doctrine.md)).
- Scenes entering with 3+ different eases and directions have choreography; every element entering from `y: 30, opacity: 0` does not.

## Restraint (visual budget)
Chrome, scaffolding and ornament draw from a visual budget whose default is zero; an element earns its place only by deepening the story, guiding attention or carrying meaning, never by filling space. Video is watched, not read: it is not a web page, poster or slide.
- A cut, hold or change of size can separate two ideas as clearly as a divider; try that before adding one.
- Never darken, blur or cover the picture to make text on top of it legible; move or resize the text, or pick another frame.
- Let picture, sound and voice carry context and let text punctuate rather than explain. No eyebrows, labels, underlines or accent highlights unless the brief or design spec asks; examples in this file are not instructions.
- Follow any stated brand or design spec. Only when none exists, fall back to a plain house style of your own choosing, and say so in the summary.

## Narration and beats
Plan per-beat direction (hero frame, entrance, hold, transition) before writing multi-scene HTML. Narration: write for the ear, short sentences, spell out numbers as spoken, open with the point, not a greeting. Timing: audio is the clock; retime scenes to the narration's real word timestamps. Never use `.en` speech models unless the audio is confirmed English (they translate instead of transcribing).

## Studio layout conventions
The editor draws one timeline row per top-level element.
1. **Every scene is a sub-composition** (a nested div with children, a title plus subtitle, a chart is its own file). Nested markup left in the root hides inside one opaque row.
2. **One caption track**: a single sub-composition host (one `data-track-index`) marked `data-track-kind="captions"` holding every caption group in order; never a row per group, never mixed with another kind. Every caption group needs a hard kill (`tl.set(el, {opacity:0, visibility:"hidden"}, group.end)`) after its exit tween so groups do not leak into later ones; this is a caption rule, not a scene rule.
3. **One element kind per track**: base video (`video` from the tag), scenes and overlays (`graphics`), captions (`captions`), audio (`audio` from the tag). Put `data-track-kind` on sub-composition hosts; give each kind its own track index (display only; layering is CSS).
4. **Safe zones**: action-safe 90% (5% inset each edge) for everything visible; title-safe 80% (10% inset) for captions and key content; two-up and 50/50 layouts keep each half inside title-safe. Overlay guides live in the preview pane, never in the HTML.
5. Check: `lint` clean, and the timeline shows a base row, one row per scene host, one caption row and the audio rows.

Talk before you build: a question gets an answer; "hold on" or "just thinking" gets no file change (offer the fix in words); an idea with no concrete change is proposed and added to the plan, not built; a felt note on a built film ("the intro feels jolty") is traced to a measurable cause, changed, and the reply says what the note meant and what moved; an approved plan is built. Keep the plan in the project (a storyboard file), never only in chat, and never overwrite locked frames. A follow-on version of the same film adds a dated section to the brief and storyboard; a different workflow or aspect is a new project.

For a product launch: ask for a real screen recording of the launched product and hold its slot with a labelled placeholder until it arrives; never approximate that product's UI (third-party tools shown as context are rebuilt faithfully from a capture); keep one continuous world across beats and scrub every cut so what persists does not jump; cursors and scrolled content leave through the window edge, not by fading mid-frame; close on the command or address with the logo landing in footage that is still moving; state the runtime at each version.

## Optional design-tool import
A frame file or storyboard section from a design tool is optional input, never required.
- **Storyboard frames are keyframes, not slides.** Two frames containing the same element describe one element's state through time: animate the element between states; never play the frames as stills. A logo in four consecutive frames at descending y is one element rising through four keyframes.
- Notes below the strip are motion intent (how to animate), not on-screen copy. A note about motion between scenes becomes a transition on the still; a note about motion inside a scene deserves real elements animated per the note, not a flat image. Do an animatic pass with stills first, then upgrade the scenes the notes single out.
- When every frame is one application screen in successive states, rebuild the UI as live DOM (code what changes state, freeze what does not) and treat each frame delta as an interaction to perform (cursor enters, clicks, the state responds), so it reads as one continuous screen recording.
- Frozen assets only: export to local files so renders stay deterministic; tokens and components come from the spec files or exports. A token for the design tool's API belongs in the environment, never in the repository.
- Validate imported motion against a reference export with a motion-energy comparison (motion PSNR); below about 15 dB means the translation is wrong (faithful is around 20+, diverging around 5). Re-check the translation, not the threshold. Never transcribe keyframe numbers by hand when a helper can decode them.

## Component-based React video frameworks
Only when the user explicitly asks for that framework as the implementation surface; no separate component. Core ideas to carry over: derive all animation from the frame counter, forbid CSS transitions and animations (they do not follow the frame clock), measure media duration in the browser before laying out, and keep compositions deterministic. Otherwise stay in HTML.

## Why every frame is a pure function of time
It makes re-renders identical, lets a render split across workers, and lets any single frame be pulled as a still to review before the full render. Per-element sound effects can be declared on the element that moves and exported as cues from the same timeline, so sound follows motion rather than a looping bed (see [audio.md](audio.md)). Review rules that cost a full re-render when missed: each illustration shows its feature, shapes finish complete and closed, pace for reading (feature scenes about 6-8 s), sped-up stretches say so in the caption, and numbers on screen match the source.
