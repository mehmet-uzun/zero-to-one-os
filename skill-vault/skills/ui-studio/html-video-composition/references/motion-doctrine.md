# Motion doctrine

Decides what happens at every seam and how every scene performs, so a multi-scene video reads as one continuous camera move instead of a stack of independently animated slides. These rules supersede generic motion advice (including "every decorative element should breathe").

Authoring order: vector ledger, then stamp seams from it, then a sustained-motion route per phase, then carriers and causes, then build scenes, then verify.

## The vector law
How scene A exits determines how scene B enters: same axis, same direction, matched speed, cut mid-motion on both sides.
1. **Axis**: x stays x, y stays y, Z stays Z.
2. **Direction**: never mirror. On Z, direction is the sign of the scale change: growing is a push (camera forward), shrinking is a pull. A receding exit answered by a grow-from-small entry is a mirrored vector, the most common violation (grow-from-small is the default element entrance).
3. **Speed**: entry initial velocity is about the exit final velocity, via mirrored eases (exit `power4.in`, entry `power4.out`, same distance and duration).
4. **Phase**: the cut lands mid-motion on both sides. Settling to rest before the cut, or starting from rest after it, is a dead beat.

## The current
Each film picks one dominant direction (default LEFT) and every ordinary seam uses it. Other vectors are reserved: upward (a conclusion or reveal rises), Z forward (deeper into the same thought), Z backward (arrival: something bigger lands), scale burst (leaving a world). Never run consecutive seams in opposing directions; a direction change needs a visible cause (click, bounce, impact) or a chapter boundary.

## The vector ledger
Write `ledger.json` at the project root before any master timeline: one row per seam with cut time, exit and entry vectors (axis plus signed direction; Z rows carry the scale sign), selectors, technique. Exit and entry must match; if a row mismatches, fix the plan, not the easing.

## Carriers
The eye follows objects. Hand a concrete carrier across the cut at matched position and velocity: a cursor mid-path, a container docking into the next layout, a mark flying into its slot, the word group of a waterfall cut. Without a natural carrier the scene heroes carry it (partial travel plus early fade, entry mid-flight). Never a crossfade (no carrier).

## Causal motion
Chain motion so each move is visibly launched by the last: click, squash, release spring, flight, impact, recoil, reveal. Effects start on the causing frame (same timeline position). Reactions scale with implied mass. A force licenses a direction change; an uncaused flip is a ping-pong.

## Performance: no idle wobble
Idle sine loops (breathe, float, drift, glow pulse) are banned as sustained motion; they read as the video waiting. A scene that finishes entering with seconds left is a planning bug: add story. Name one route for every phase between entry and exit:
| Route | What it is |
|---|---|
| Staged reveals | Hold content back; pay it off on narration beats (default for two or more content groups) |
| Camera with intent | Mapped scale and pan: establish wide, travel, arrive on the subject |
| Sequenced UI life | Progress advances, highlights step, counts tick |
| Animated sequences | A card files into a stack, an item is dragged, a result assembles |
| Cursor-led action | An oversized cursor walks the eye to a trigger; its click ignites the next beat |

Test: pause at any second; something meaningful must be mid-flight. Schedule a 0.3-0.75 s stillness between the major action and its result (the dramatic comma).

## Timing intents
Single entry up to about 800 ms; longer buildup is a multi-element stagger. Exit is about 75% of entry (cut-the-curve inverts this: entry about 127% of exit). Total stagger up to 500 ms; with 8 or more elements tighten the per-item delay. Forbidden eases: `bounce.out`, `elastic.out`; entry overshoot `back.out(1.4-1.7)` is fine. Similar elements share one ease and duration intent. Use only 2-3 inter-scene transitions per film and repeat them; the default boundary is cut-the-curve in the current's direction.

## Seam catalog (parameters)
Seven techniques; principle: cut at peak velocity, match direction and speed on both sides.
| # | Technique | Scope | Axis | Use |
|---|---|---|---|---|
| 1 | Zoom-through | within-scene text swap | Z forward | going deeper into the same thought |
| 2 | Inverse zoom-through | arrival or payoff | Z backward | something bigger lands |
| 3 | Cut the curve | between scenes | X or Y | the default boundary |
| 4 | Waterfall cut | text-to-text seam | X per word | word-level handoff between big-text beats |
| 5 | Rack-focus blur-cut | same-surface state swap | X, Y or Z | the one cut you want seen; at most once per about 8 s |
| 6 | Waterfall entry | in-scene arrival | Y from below | title cards, segment openers, list intros |
| 7 | Nudge curve | in-scene group slide | X or Y | repositioning a composed group |

**Z sign table**: push exit grows 1 to 1.2 and entry grows 0.75 to 1; pull exit shrinks 1 to 0.8 and entry shrinks 1.25 to 1. Banned mirrors: a receding exit answered by grow-from-small, and a push exit answered by an oversized retraction; this binds the incoming scene's own entrances during the seam window (cut plus about 0.5 s). Hold the incoming frame composed, or match the sign.

**Blur logic**: peak 10 px on text-scale subjects (20 px smears letterforms into a glitch), 18-20 px on full-frame surfaces. Same peak on both sides of the swap frame. Blur the wrapper, never children; never blur a `<video>` directly; never blur and fade in one tween on one element.

**1. Zoom-through** (about 0.4 s, headlines only): exit scale 1 to 1.2, blur 0 to 10 px, `power3.in` over 0.2 s, opacity to 0.15 as a separate linear tween; cut with `tl.set` (incoming 0.75, blur 10 px, opacity 0.15); entry 0.75 to 1, blur to 0, opacity to 1, `expo.out` over 0.5 s. Never both texts visible.
```js
tl.to(".a", { scale: 1.2, filter: "blur(10px)", duration: 0.2, ease: "power3.in", overwrite: "auto" }, EXIT);
tl.to(".a", { opacity: 0.15, duration: 0.2, ease: "none" }, EXIT);
tl.set(".a", { opacity: 0 }, EXIT + 0.2);
tl.set(".b", { opacity: 0.15, scale: 0.75, filter: "blur(10px)" }, EXIT + 0.2);
tl.to(".b", { scale: 1, filter: "blur(0px)", opacity: 1, duration: 0.5, ease: "expo.out" }, EXIT + 0.2);
```
**2. Inverse zoom-through** (about 0.7 s, 30% exit and 70% entry): exit 1 to 0.8, blur to 10 px; cut in at scale 1.25; entry 1.25 to 1, `expo.out`. The incoming scene arrives as a composed frame inside the retracting wrapper; staged entrances run after it settles.
**3. Cut the curve** (about 0.6 s; directions left, right, up, down): partial travel of about 12% of the frame (about 230 px at 1920), never off-screen. Left: exit `x: 0 to -230`, entry `x: +230 to 0`. Mirrored eases (`power4.in` then `power4.out`, same distance and duration) are the two halves of one `power4.inOut`. Exit opacity completes at about 25-30% of travel; entry ignites at about 0.35 opacity mid-path; the last fading element dies right at the cut. The root must be opaque (`background: var(--canvas-deep, #000)`) or the mid-window cut flashes white.
```js
tl.to(".scene-a", { opacity: 0, duration: 0.33, ease: "power2.in" }, CUT - 0.33);
tl.to(".hero-a", { x: -230, filter: "blur(8px)", duration: 0.33, ease: "power4.in", overwrite: "auto" }, CUT - 0.33);
tl.set(".scene-b", { opacity: 1 }, CUT);
tl.set(".hero-b", { x: 230, filter: "blur(8px)" }, CUT);
tl.to(".hero-b", { x: 0, filter: "blur(0px)", duration: 0.33, ease: "power4.out" }, CUT);
```
**4. Waterfall cut**: travel 230 px; exit 0.34 s `power4.in` with a 0.18 s fade starting with x and a 0.022 s reading-order stagger; entry 0.3 s `power4.out`, start opacity 0.35, gaps 0.05 s times 0.84 decay (an accelerating cascade). One direction per chain; preset all words to `x: +230, opacity: 0` at build time (`immediateRender: false` alone leaves unstarted words visible). A short first beat may exit whole-line with its fade ending about 0.02 s before the cut.
**5. Rack-focus blur-cut**: outgoing stays fully opaque until the cut; `power2.in` and `power2.out`; cut at peak blur (at least 6 px, peak 8-12 px, 16-18 px maximum); scale about 1.06 sells it as optics; fire only at a narrative beat, never during a caption or hold.
**6. Waterfall entry** (arrival, not a seam): binary 0 to 1 via `tl.set` (never fade); elements whip in from below, one direction; next element starts within +-2 frames of the previous settling; gaps shrink across the cascade and the last element snaps. By weight: anchor/heavy y 60-80 px, 0.16-0.20 s; normal word 40-50 px, 0.13-0.16 s; light or punctuation 30-48 px, 0.10-0.13 s. Ease `power4.out` (`expo.out` for extra snap), never `.inOut`.
**7. Nudge curve** (three tweens on one property): ramp-in `power3.in` about 10% of distance in about 20% of time; burst linear about 65% in about 18%; tail `power4.out` about 25% in about 62%. The tail is at least 3x the ramp-in in time (lengthen the time, not the distance, or use `power5.out`). Reveal new content during the burst.

## The seam gate (verify, do not eyeball)
Per seam, numerically: ledger-row consistency; exit still moving at the cut; entry mid-flight (never from rest); measured direction equals ledger direction; entry and exit speed match (warning); zero overlap (one side visible per frame, the cut is not a dissolve); Z-sign rule on both sides, including the incoming scene's own entrances; carrier rect continuity with ancestor scale included. Where no verifier script is available, sample element transforms at cut -0.1 s, cut and cut +0.1 s from `window.__timelines` and check these by hand; `snapshot` the cut frames.

Rules no script can check: any edit to a scene's first or last second (including retiming to new narration) re-opens that seam; audio is the clock (retime scenes to the narration's real word timestamps, never rush a read); clip-gating gotcha (the usual cause of a zero-overlap failure): a clip whose `data-start` precedes its entry tween is un-hidden at its initial opacity, so set initial `autoAlpha: 0` and `data-start` equal to the cut time, never earlier.

## Anti-patterns
| Do not | Instead |
|---|---|
| Author each scene's entrance in isolation | Write the vector ledger first |
| Crossfade between scenes | Cut the curve in the current's direction |
| Finish the exit, then change scene | Cut mid-motion on both sides |
| Start an entry from rest | Enter at least 50% through the notional path |
| Two texts visible during a zoom-through | Hard cut at blur peak |
| Full off-screen moves | Partial travel about 12% plus early fade |
| `.inOut` eases on either side of a cut | Mirrored `power4.in` and `power4.out` |
| Idle wobble to fill time | Assign a sustained-motion route or add story |
| Direction flip without cause | Spend a force or keep the current |
| Reaction a few frames after its cause | Same-frame ignition |
| Action jumps straight to result | Stillness before climax |
| Equal gaps in a waterfall | Shrink gaps by 0.84 per word |
| Unpainted root behind a mid-window cut | Opaque stage ground |
