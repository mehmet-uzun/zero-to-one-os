# Keyframes

Keyframes are a pose contract: visible states, continuous subject identity, a seek-safe runtime, and verified pixels. Keyframes own visual motion, not clip assembly (source cuts are in [editing-recipes.md](editing-recipes.md)).

## Procedure
1. Name the moving subject, the poses needed to prove the motion (including the final state), and the runtime.
2. Pick the smallest mechanism that proves the idea (table below).
3. Author seek-safe keyframes; register the runtime instance only after the build completes (building inside `document.fonts.ready` is fine).
4. Verify with `check` (it runs lint), `keyframes`, one focused `--shot`, and snapshots at proof times.
5. If proof fails, fix the source keyframes and rerun the smallest failing diagnostic before rendering.

## Contract
- Keyframe visible channels, not hidden helper state. Preserve object identity when continuity matters; crossfade only when the intent is replacement.
- Hold readable or semantic states long enough to see. The final frame is part of the animation: do not reset to rest and do not end on black unless asked.
- Editing a starter scene: preserve layout, copy, assets, colors and final state unless asked to redesign.
- Derive distances and timings from the real geometry and duration; do not copy numbers from examples.

## Runtime rules
- GSAP: build at page load or inside `document.fonts.ready`, register only after the build completes, `gsap.timeline({ paused: true })`, register at `window.__timelines[compositionId]` (equal to the root id), no `tl.play()`, finite repeats. Labels for semantic states; position parameters rather than chained delays; `immediateRender: false` on later `from`/`fromTo` that touch the same property.
- CSS keyframes: finite duration and iteration count, deterministic delay, `animation-fill-mode: both`, `data-start` when timing belongs to a clip.
- Anime.js: create synchronously, `autoplay: false`, finite loops, push every instance to `window.__hfAnime`.
- Web Animations: finite `duration`, `fill: "both"`, deterministic construction; verify with `--shot` and snapshots.
- Never for render-critical motion: `Date.now()`, `performance.now()`, unseeded `Math.random()`, hover or scroll triggers, timers, a timeline registered before its async build finishes, unregistered `requestAnimationFrame`, infinite loops.

Skeleton:
```js
const root = document.querySelector("[data-composition-id]");
const tl = gsap.timeline({ paused: true });
tl.addLabel("state-a", 0);
tl.to(".subject", { keyframes: [
  { x: 0,   opacity: 1, duration: 0.2 },
  { x: 120, opacity: 1, duration: 0.4, ease: "power2.out" },
  { x: 100, opacity: 1, duration: 0.2, ease: "power2.inOut" } ], ease: "none" });
window.__timelines[root.dataset.compositionId] = tl;
```
Forms: array keyframes (pose ladder, per-step ease), percentage keyframes, property arrays; `ease: "none"` on the parent when each stop has its own ease, or `easeEach`. For one subject moving between two boxes prefer one continuous transform tween or FLIP; extra eased segments read as hitches.

## Channels
Prefer: `x/y/z`, `xPercent/yPercent`, `scale`, rotation, `skew`, `transformOrigin`, `opacity`, `clip-path`, masks, CSS variables, SVG path and dash values, camera transforms, shader uniforms. Avoid: `top/left/right/bottom`, `width/height`, margin and padding, `display`, `visibility`, late DOM creation, helper overlays doing the subject's motion. For visibility use `autoAlpha` on a non-clip wrapper or a zero-duration `tl.set()` at an explicit boundary; never on `.clip`.

## Mechanism choice
| Need | Mechanism | Verify |
|---|---|---|
| Same subject changes box or hierarchy | shared element or FLIP | one identity moves, no substitute crossfade |
| Subject follows a visible route | path travel (motion path or sampled x/y/z) | strip shot at bends |
| Stroke grows or traces | stroke draw (draw plugin or dash fallback) | partial mid frame, complete final |
| Shape becomes another shape | morph (convert primitives to paths) | first, mid, final snapshots |
| Reveal boundary is visible | clip, mask or shader uniform | edge frames, final unclipped |
| Many items move in order | stagger or indexed delay | first, middle, last timing |
| Text itself moves | line, word, character or band subdivision | strip plus final readability |
| Surface bends, stretches, crops | parent/child counter-transform | no accidental warped final |
| UI has states | explicit state machine | snapshots hit states in order |
| Scene has depth | DOM 3D, Three.js or WebGL camera/object keyframes | angled shot, overlap snapshot |

Scale alone is fake depth: use perspective on a stable parent, `transform-style: preserve-3d`, z travel, rotation, occlusion and layer order. For canvas or WebGL, keyframe camera, target, object transform, material opacity and shader uniforms through deterministic state derived from timeline time, and prove it with `--ghost`. Imported model animation scrubs through its mixer driven by timeline time, never a clock.

## Timing
Anticipation only when it clarifies cause. Hold the peak long enough to prove the mechanism; follow-through sells energy. Overshoot only for elastic or tactile subjects. Constant-speed path travel usually needs `ease: "none"`. Repeated elements get ordered offsets. Final lockups hold longer than transition poses. Do not overlap tweens that write the same transform property unless verified. Avoid large clip-path or mask changes while the same hero surface also scales or travels; nest reveals after the main move settles.

## Proof tools
```bash
npx hyperframes check                       # runs lint too
npx hyperframes keyframes .                  # add --json, --runtime all
npx hyperframes keyframes . --selector "<sel>" --shot "<file>" --samples <n>
npx hyperframes keyframes . --selector "<sel>" --shot "<file>" --layout strip --from <t0> --to <t1>
npx hyperframes keyframes . --shot "<file>" --ghost --angle <iso|top|side|'yaw,pitch'>
npx hyperframes snapshot . --at <times>
npx hyperframes snapshot . --range <t0>,<t1> --frames 8   # one stretch, around a hero move
```
Studio's keyframe diamonds and motion-path handles rewrite the GSAP script in the composition file, so read the file (or `history --since mine`) before editing motion the person may have changed.
| Tool | Proves |
|---|---|
| `keyframes` | targets, explicit stops, paths, composed parent/child motion, CSS stops, Anime registration |
| `--shot` | ghosts, route shape, time spacing, DOM 3D projection |
| `--layout strip` | in-place motion, overlaps, contact, subtle scale or opacity, text waves |
| `--ghost` | canvas, WebGL, shader motion, rendered 3D |
| `snapshot --at` | masks, text readability, full state, final lockup, black or reset tails |

Choose snapshot times for first frame, proof poses, final minus hold, and exact final. Reading output: `flat` means no middle poses; even ghost spacing means constant speed; clustered ghosts mean slow-in or settle; large gaps mean fast travel. A helper-selector shot is not proof; trust painted pixels over logs.

## Failure and fix
| Failure | Fix |
|---|---|
| endpoint only | add middle poses, hold peak, rerun `--shot` |
| identity break | keep one element alive, shared source and final boxes |
| fake 3D | add z or camera travel, occlusion, angled proof |
| wrong final | add a final hold; snapshot final minus hold and exact final |
| unseekable runtime | pause autoplay, remove timers, register the instance after the build completes |
| unreadable text | preserve line boxes, reduce displacement, add a final hold |

Done: lint, check, keyframes, one focused shot and snapshots confirm first frame, proof poses, final minus hold, exact final, subject-owned motion, no debug overlays.
