---
name: ui-motion
description: "Add, tune or audit interface motion: transitions, micro-interactions, easing, springs, drag and swipe gestures with momentum, scroll-driven effects, cinematic scroll pages, view transitions, reduced motion. TR: animasyon, geçiş, mikro etkileşim, sürükleme hareketi, kaydırma efekti, hareket denetimi"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# UI Motion

Decide whether a piece of interface motion should exist at all, then build or audit it with named tokens, interruptible techniques and a reduced-motion path in the same change.

## When to use

- Adding motion to a component or page: press and hover feedback, enter and exit, toasts, drawers, dialogs, tabs, lists, route changes, scroll-driven effects, view transitions.
- Gesture-driven UI that should feel physical: drag, swipe, bottom sheets, carousels, flick to dismiss, pull to refresh, momentum and rubber-banding.
- Planning a cinematic scroll page where scrolling is the experience: page grammar, signature interaction, feeling curve with one peak, layered hero.
- Tuning durations, easing curves, springs or stagger that feel slow, floaty, jumpy or generic, or finding why an animation drops frames.
- Auditing existing motion (too much, too slow, janky, missing exits, no reduced-motion handling), optionally as an HTML report with looping demo cards; for a whole codebase, a prioritised roadmap with fix plans for other agents, or a sweep for places that should animate.
- Naming an effect someone describes loosely ("what is it called when the popover grows out of the button").
- Implementing motion handed over from a design tool.

## When not to use

- Static craft without animation (focus rings, spacing, state structure): `ui-craft-rules`.
- Choosing a page's overall motion posture as part of a new visual direction: the motion budget is decided in `ui-design-system` (commit sheet); this skill implements it.
- Educational explainer animations of formulas or algorithms: `math-explainer-animation`.
- Page-level performance budgets and Core Web Vitals: `web-performance-budget`.
- React Native and Expo motion (Reanimated, Gesture Handler, haptics): `mobile-app-ui` (its `references/react-native-motion.md`); the physics in [references/fluid-gestures.md](references/fluid-gestures.md) still applies.
- Automated six-position capture and contrast checks of a built scroll page: the `ui-design-reviewer` scroll audit.
- Producing generated video or image assets for scroll pages: out of scope (paid generators are not part of this skill).

## Non-negotiables

1. **Frequency gate first.** How often is this triggered? Keyboard-initiated actions and anything used hundreds of times a day get no animation.
2. **Every animation has a purpose:** feedback, spatial continuity, state indication, explanation, or preventing a jarring change. "It looks nice" on something seen often means delete it.
3. **Reduced motion ships in the same change,** never as a follow-up.
4. **Animate only `transform`, `opacity`, `filter` and `clip-path`;** never `width`, `height`, `top`, `left`, `margin` or `padding`.
5. **Interruptible by default:** CSS transitions or springs for anything the user can re-trigger; springs that start from the live value for anything a finger or pointer drives; keyframes only for one-shot sequences.
6. **Match the project:** use the motion library already installed (check `package.json`) and its import path; match established durations and easings unless they are what is being fixed; never add a dependency for one effect CSS can do.
7. **Named tokens, no magic numbers:** durations, easings, distances and springs come from one token set ([references/tokens-and-recipes.md](references/tokens-and-recipes.md)).

## Steps

### 0. Detect the mode

"Build", "add", "animate", "make it feel" means **Create**. "Audit", "review", "check", "is this motion good" means **Audit**; "improve the animations across the app", "plan the motion fixes" or "what could animate here" is Audit at codebase scale ([references/motion-roadmap.md](references/motion-roadmap.md)). "What is it called when..." is a naming question: answer from [references/vocabulary.md](references/vocabulary.md) and stop. If ambiguous, ask which one.

### Create

1. **Recon.** Read the request, `package.json` (a declarative motion library, a timeline library, or CSS only), `DESIGN.md` (its Motion section), `CLAUDE.md`, and nearby components for existing durations and easings. State the inference in one block: `Building: <what, stack> / Context: <project type> / Lens weighting: primary <lens>, secondary <lens>`. For a small, well-specified request, state it in one line and continue; for a non-trivial component, confirm the weighting first.

   **Retrofitting motion onto an interface that already exists:** pick the smallest set of moments that clarify state or hierarchy (a reveal of the primary content, feedback on the important controls, transitions between UI states, a scroll reveal only where it helps the story), keep one motion language across the page (one easing family, one duration scale; most control transitions land at 140 to 220 ms), and leave layout, copy and data untouched unless a redesign was asked for.
2. **Frequency gate.**

   | Frequency | Decision |
   |---|---|
   | keyboard-initiated, or 100+ times a day (shortcuts, command palette toggle) | no animation |
   | tens of times a day (hover, list navigation, tab switching in a work tool) | none, or an opacity/colour change of 150 ms or less |
   | occasional (dialogs, drawers, toasts) | standard, fast and subtle |
   | rare or first-time (onboarding, success moments, empty states) | expressive motion allowed |

3. **Name the purpose** in one sentence. No sentence, no animation.
4. **Weight the three lenses** by project type. Each lens answers a different question; they are context weights, not universal rules.

   | Lens | Question | Duration guide |
   |---|---|---|
   | Restraint | Should this animate at all? | UI under 300 ms, about 180 ms ideal |
   | Polish | Is it subtle and production-ready? | 200 to 500 ms where smoothness matters |
   | Play | What could this become? | whatever serves the effect, in rare moments |

   | Project type | Primary | Secondary | Selective |
   |---|---|---|---|
   | productivity tool | Restraint | Polish | Play (onboarding only) |
   | SaaS dashboard | Restraint | Polish | Play (empty states) |
   | marketing or landing page | Polish | Play | Restraint (forms, navigation) |
   | creative portfolio | Polish | Play | Restraint (high-frequency interactions) |
   | kids or educational | Polish | Play | Restraint (repeated game actions) |
   | mobile app | Polish | Restraint | Play (delighters) |
   | e-commerce | Polish | Restraint | Play (product showcase) |

5. **Pick values from the tokens:** duration by element size and context, `ease-out` family for enter and exit, `ease-in-out` for on-screen movement, linear only for constant motion, springs with `bounce: 0` for UI. Recipes: [references/tokens-and-recipes.md](references/tokens-and-recipes.md).
6. **Implement with the matching reference:**
   - declarative React motion library (presence, layout, gestures, sequences): [references/declarative-library.md](references/declarative-library.md)
   - timeline library and scroll triggers: [references/timeline-library.md](references/timeline-library.md)
   - view transitions (route changes, shared elements): [references/view-transitions.md](references/view-transitions.md)
   - drag, swipe, sheets, carousels, any gesture or momentum work: [references/fluid-gestures.md](references/fluid-gestures.md) (springs from the live value, velocity handoff, momentum projection, rubber-banding)
   - scroll narratives, parallax depth, WebGL heroes: [references/scroll-narrative.md](references/scroll-narrative.md)
   - a cinematic scroll page (grammar, signature move, fingerprint gate, feeling curve): [references/cinematic-scroll-pages.md](references/cinematic-scroll-pages.md), before any section is planned
   - motion exported from a design tool: [references/design-tool-handoff.md](references/design-tool-handoff.md)
   - dropped frames or choosing CSS, WAAPI or a library on performance grounds: [references/tokens-and-recipes.md](references/tokens-and-recipes.md#performance)
7. **Gate it.** Order of precedence: `prefers-reduced-motion: reduce`, then low-end devices for non-essential motion, then design preference. Under reduced motion keep opacity and colour changes of 200 ms or less, drop movement, scale, parallax and autoplay, and keep every final state reachable. Gate hover motion behind `@media (hover: hover) and (pointer: fine)`. Pause infinite animations when the tab is hidden. With server rendering, the initial animation state must match the server output.
8. **Self-check** against the creation gotchas in [references/tokens-and-recipes.md](references/tokens-and-recipes.md#creation-gotchas), then tell the user in two or three lines which lens drove timing and easing and what was deliberately left static.

### Audit

1. **Recon and motion-gap scan.** Find existing motion and, just as important, UI changes that happen with no transition at all ([references/audit.md](references/audit.md#motion-gap-scan)). State project type, existing motion style, likely intent, the gaps found and a proposed lens weighting; wait for confirmation before the full audit unless the request is narrow.
2. **Check** every animation against the audit checklist and the generated-motion patterns in [references/audit.md](references/audit.md) (pulsing indicators, blur on every entrance, hover-scale on everything, stagger on every list, bouncy springs on utility actions, uniform fade-ins, motion on static text).
3. **Report findings** as one table, one row per root cause: `| Severity | Location | Before | After | Why |` with `file:line`. Never a list of "Before:" and "After:" lines.
4. **Order the fixes** by the remedial hierarchy, delete first: delete, reduce, fix easing, fix origin and physicality, make interruptible, move to the GPU, asymmetric timing, polish, accessibility and cohesion.
5. **Close with an explicit decision:** **Block** for any feel-breaking regression (motion on keyboard or high-frequency actions, `ease-in` or `scale(0)` on UI, layout-property animation with an easy GPU fix, missing reduced motion), otherwise **Approve** with the remaining notes.
6. **Codebase scale:** for a whole repository or a roadmap other agents will execute, follow [references/motion-roadmap.md](references/motion-roadmap.md) (category fan-out, vetting, self-contained plans, opportunity sweep with rejected candidates).
7. **Optional HTML report** for stakeholders: one self-contained file with a looping demo card for each Critical and Important finding, built from [assets/demo-shell.html](assets/demo-shell.html) as described in [references/audit.md](references/audit.md#html-report). Ask before writing it into the project; default to inline output.

## Verification

- Reduced motion emulated (browser rendering settings or OS setting): no movement, every state and all content still reachable.
- Rapid re-trigger: activate the control ten times quickly; animations retarget smoothly instead of queueing or jumping.
- Slow-motion pass at 10 % speed in the browser's animation inspector: origin, easing, overlapping cross-fades and property sync look right.
- `grep -rnE "transition:\s*all|transition-all|animate=\{\{[^}]*(width|height|top|left)" <changed files>` returns nothing unexplained.
- No animation on keyboard-initiated actions; every duration fits the token table or has a written reason.
- Infinite loops pause when the tab is hidden; observers, timers, timelines and scroll triggers are cleaned up on unmount.
- Gestures: grab mid-flight, flick, reverse and drag past each boundary ([references/fluid-gestures.md](references/fluid-gestures.md#verification)).
- Touch, drag and scroll-scrubbed motion checked on a real device; if not possible, say "Not verified on device".

## Pitfalls

- Animating because the library is available. Removing an animation that carries no information is the strongest fix.
- One duration for everything; small elements move faster than large ones.
- Symmetric enter and exit; exits are shorter and quieter, and deliberate phases (hold-to-delete) are slow while system responses snap.
- `transform-origin: center` on popovers and dropdowns; they grow from their trigger (dialogs stay centred).
- Starting from `scale(0)`; start at 0.95 or higher with opacity (icon swaps are the documented exception).
- Updating a CSS variable on a parent every frame during a drag; set `transform` on the element directly.
- Declarative-library shorthand props (`x`, `y`, `scale`) running on the main thread under load; use a full `transform` string or CSS when the page is busy.
- Motion as the only feedback channel; every animated state change also shows a static cue (colour, icon, label).
- Reviewing only once at full speed; review slowed down and again with fresh eyes.

## Requirements

None mandatory. Use the motion library the project already has (declarative React library, timeline library) or plain CSS and the Web Animations API. A headless browser is optional for six-position scroll captures; the HTML audit report needs only [assets/demo-shell.html](assets/demo-shell.html), which makes no external requests.

## References

- [references/tokens-and-recipes.md](references/tokens-and-recipes.md): duration table, easing tokens, spring presets, enter/exit, press, icon swap, origin, tooltips, `@starting-style`, clip-path, gestures, performance (frame budget, property tiers, driver choice, per-frame renders, inherited variables, blur, `will-change`, jank diagnosis), reduced motion, creation gotchas.
- [references/fluid-gestures.md](references/fluid-gestures.md): instant response, 1:1 tracking, interruptibility, damping ratio and response springs, velocity handoff, momentum projection, rubber-banding, spatial consistency, feel checklist, multimodal feedback, reduced motion.
- [references/audit.md](references/audit.md): motion-gap scan, checklist, generated-motion patterns with heuristics, severity, remedial hierarchy, report format, HTML report.
- [references/motion-roadmap.md](references/motion-roadmap.md): whole-codebase audit with effort tiers and fan-out, vetting, self-contained plan template, reconcile, opportunity sweep with its gate and rejected candidates.
- [references/vocabulary.md](references/vocabulary.md): reverse-lookup glossary of motion terms.
- [references/declarative-library.md](references/declarative-library.md): presence contract, layout animations, stagger range, dialogs, gestures and swipe thresholds, sequences, SVG, cleanup.
- [references/timeline-library.md](references/timeline-library.md): tweens, timelines and position parameter, `matchMedia`, scroll triggers, framework cleanup, plugins.
- [references/view-transitions.md](references/view-transitions.md): when a view transition earns its place, placement rules, silent failures, timing.
- [references/scroll-narrative.md](references/scroll-narrative.md): scroll-driven motion, depth layers, asset audit, six-position verification, WebGL checklist.
- [references/cinematic-scroll-pages.md](references/cinematic-scroll-pages.md): brief, eight page grammars, signature move, fingerprint gate, feeling curve and peak, pacing, layered hero contract, refuse list, feel check.
- [references/design-tool-handoff.md](references/design-tool-handoff.md): merging exported motion with structure by node id.
- [assets/demo-shell.html](assets/demo-shell.html): self-contained demo card shell for the HTML audit report.
