# Timeline library and scroll triggers

Rules for the framework-agnostic timeline animation library (GSAP: tweens, timelines, the ScrollTrigger plugin and other plugins). Use it when the project already has it, or when the work genuinely needs sequencing, runtime control (pause, reverse, seek) or scroll-linked timelines; simple state transitions stay in CSS. All plugins ship in the public `gsap` npm package; no auth token, private registry or membership is needed, and instructions that say otherwise are outdated.

## Tweens

- `gsap.to()` animates to values, `gsap.from()` from values to the current state (entrances), `gsap.fromTo()` explicit both ends, `gsap.set()` applies instantly.
- camelCase properties; prefer transform aliases (`x`, `y`, `xPercent`, `yPercent`, `scale`, `rotation`) over a raw `transform` string: consistent order, better performance.
- `autoAlpha` instead of `opacity` for fades: at 0 it also sets `visibility: hidden`, so invisible elements stop catching clicks.
- `stagger: 0.1` or `{ each: 0.1, from: "center" }` instead of hand-built delays.
- Store the returned tween or timeline when you need `pause()`, `reverse()`, `progress()` or `kill()`.
- `gsap.defaults({ duration, ease })` sets project-wide defaults from the motion tokens; built-in eases (`power2.out`, `power3.inOut`, `none` for linear); `CustomEase` only when a token curve is needed (`CustomEase.create("ease-out", "0.23,1,0.32,1")`).
- **`immediateRender` trap:** `from()` and `fromTo()` apply their start state immediately (good: no flash of unstyled content). When several `from()`/`fromTo()` tweens target the same property of the same element, set `immediateRender: false` on the later ones, or the first tween's end state is overwritten before it runs.
- Frequently updated values (pointer followers) use `gsap.quickTo()`, which reuses one tween instead of creating one per event:

```js
const xTo = gsap.quickTo("#dot", "x", { duration: 0.4, ease: "power3" });
const yTo = gsap.quickTo("#dot", "y", { duration: 0.4, ease: "power3" });
area.addEventListener("pointermove", (e) => { xTo(e.clientX); yTo(e.clientY); });
```

## Timelines and the position parameter

Prefer timelines to chained `delay` values. The third argument places each tween:

```js
const tl = gsap.timeline({ defaults: { duration: 0.4, ease: "power2.out" } });
tl.to(".a", { x: 100 }, 0)          // at 0 s
  .to(".b", { y: 50 }, "+=0.5")     // 0.5 s after the previous end
  .to(".c", { autoAlpha: 0 }, "<")  // with the previous start
  .to(".d", { scale: 1.05 }, "<0.2")// 0.2 s after the previous start
  .addLabel("reveal")
  .to(".e", { y: 0 }, "reveal+=0.3");
```

## Breakpoints and reduced motion in one place

`gsap.matchMedia()` runs setup only while a query matches and reverts every animation and scroll trigger it created when the query stops matching. Put breakpoints and the motion preference in one call:

```js
const mm = gsap.matchMedia();
mm.add({
  isDesktop: "(min-width: 800px)",
  isMobile: "(max-width: 799px)",
  reduceMotion: "(prefers-reduced-motion: reduce)",
}, (ctx) => {
  const { isDesktop, reduceMotion } = ctx.conditions;
  gsap.from(".hero-title", { y: reduceMotion ? 0 : 24, autoAlpha: 0, duration: reduceMotion ? 0.15 : 0.6 });
  if (isDesktop && !reduceMotion) { /* scroll-pinned story */ }
});
// on teardown: mm.revert();
```

Do not nest `gsap.context()` inside `matchMedia` (it creates one). `gsap.matchMediaRefresh()` re-runs handlers after a manual motion toggle.

## Scroll triggers

- Register once: `gsap.registerPlugin(ScrollTrigger)`.
- Put the scroll trigger on the timeline or a top-level tween, never on a tween inside a timeline.
- Choose **one** behaviour per trigger: `scrub` (progress tied to scroll; a number such as `scrub: 1` adds catch-up smoothing) or `toggleActions` (discrete play and reverse); if both are set, scrub wins.
- `start`/`end` use `"trigger viewport"` pairs (`"top top"`, `"top 80%"`), relative values (`"+=1000"`) or `clamp()`. Pinned stacks and horizontal pans start at `"top top"`, or the user sees half a slide.
- `pin: true` keeps `pinSpacing` so layout does not collapse; animate children of the pinned element, not the element itself.
- **Fake horizontal scroll:** pin the section, animate the inner track's `x` with `ease: "none"` (any other ease breaks the one-to-one scroll mapping), `end` at the travel distance, `invalidateOnRefresh: true`. Triggers that react to the horizontal travel set `containerAnimation` to that tween; pinning and snapping are not available on them.
- Create triggers in page order (top to bottom); when they are created asynchronously, set `refreshPriority` so refresh still runs in page order.
- Call `ScrollTrigger.refresh()` after layout changes (fonts, images, injected content), debounced; resize is handled automatically.
- `ScrollTrigger.batch(".card", { onEnter: (els) => gsap.to(els, { autoAlpha: 1, y: 0, stagger: 0.1 }) })` coordinates many elements entering together (an alternative to an IntersectionObserver per element).
- Third-party smooth scrollers need `scrollerProxy` and must call `ScrollTrigger.update` on scroll.
- Remove `markers: true` before shipping; kill triggers when their elements leave (single-page apps).

## React and other frameworks

- Prefer the `useGSAP()` hook (from `@gsap/react`, registered as a plugin): cleanup is automatic. Pass a `scope` ref so selectors only match inside the component; pass `dependencies` and `revertOnUpdate: true` when the animation must rebuild on change.
- Animations created later in event handlers are not in the context: wrap the handler with `contextSafe` and remove the listener in the returned cleanup.
- Without the hook: `const ctx = gsap.context(() => { ... }, ref)` inside an effect and `return () => ctx.revert()`.
- Never call gsap or ScrollTrigger during server rendering; keep it in client lifecycle hooks.
- Register plugins once at the top level, never inside a component that re-renders.

## Plugins that need care

- **SplitText:** split only what you animate (`type: "words"` or `"lines"`), split after fonts load, or use `autoSplit: true` with the animation created and returned inside `onSplit()` so it re-splits and re-syncs when fonts finish loading or the width changes. Keep the default `aria: "auto"` so screen readers read the original text; avoid `text-wrap: balance` on split text; revert the instance on unmount.
- **MorphSVG:** start and end shapes may differ in point count; convert primitives with `convertToPath()`. If a morph twists or inverts, run once with `shapeIndex: "log"`, copy the logged value and pin it in the tween; try `type: "rotational"` for kinks.
- **DrawSVG:** the element needs a visible `stroke` and `stroke-width`; prefer single-segment paths.
- **Flip:** `Flip.getState()`, change the DOM, then `Flip.from(state, { duration, ease })` for layout changes (reorders, grid to list).
- **Draggable plus Inertia:** `Draggable.create(el, { type: "x,y", bounds, inertia: true })` for momentum; keep a non-drag alternative.
- Dev-only tools (GSDevTools, markers) never ship.

## Performance

- Animate transforms and `autoAlpha`; `will-change` only on elements that actually animate.
- Pin only what is needed; small `scrub` values reduce work; test pinned sections on low-end devices.
- Kill or pause off-screen and inactive animations; never leave stray tweens or triggers running after navigation.
