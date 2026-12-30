# Tokens and recipes

One token set, a handful of recipes, and the rules that keep motion fast, interruptible and accessible. Library-specific code lives in the other references.

## Durations by element

| Element | Duration |
|---|---|
| press feedback | 100-160 ms |
| tooltip, small popover | 125-200 ms |
| dropdown, select, menu | 150-250 ms |
| toggle, expand and collapse | 100-200 ms |
| route change (slide) | 150-250 ms |
| skeleton or fallback to content | 200-400 ms |
| dialog, drawer, sheet | 200-500 ms |
| shared-element morph | 300-500 ms |
| marketing or explanatory sequence | longer when the sequence carries the story |

Smaller elements move faster than large ones. A UI duration above 300 ms needs a written reason. Stagger between items: 30-80 ms (declarative libraries often use 50-100 ms); a long stagger makes the interface feel slow and never blocks interaction.

## Token block

```css
:root {
  /* durations */
  --dur-instant: 80ms;    /* subsequent tooltips, badge updates */
  --dur-fast: 160ms;      /* press, hover, icon swap, chip toggle */
  --dur-normal: 240ms;    /* dropdown, popover, small enter */
  --dur-slow: 400ms;      /* dialog, drawer, page element enter */
  --dur-deliberate: 600ms;/* hero entrance, full-page transition; rare */

  /* easing: strong custom curves, never the weak built-ins */
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);       /* enter and exit */
  --ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);   /* movement while visible */
  --ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);    /* sheets and drawers */
  --ease-icon: cubic-bezier(0.2, 0, 0, 1);          /* icon cross-fades without a spring */
  --ease-overshoot: cubic-bezier(0.34, 1.56, 0.64, 1); /* Play lens, rare moments only */

  /* distances and scales */
  --move-xs: 4px; --move-sm: 8px; --move-md: 16px; --move-lg: 24px;
  --scale-press: 0.96;    /* pick one value per product, never below 0.95 */
  --scale-enter: 0.95;
}
```

Easing by situation: entering or exiting the screen uses `--ease-out` (fast start, the user sees immediate response); moving or morphing while visible uses `--ease-in-out`; colour and hover changes may use plain `ease`; constant motion (progress, marquee, scroll-scrubbed horizontal travel) uses `linear`. Never `ease-in` on UI: it delays the moment the user is watching most, so an `ease-in` dropdown at 300 ms feels slower than an `ease-out` one at the same duration. Exits use the same out-family as enters, just shorter and smaller.

Brand personality drives the curve: elastic or bouncy easing suits a playful brand's rare moments, never a bank, never error states, never frequently repeated interactions.

## Springs

| Preset | Config | Use |
|---|---|---|
| ui | `{ type: "spring", duration: 0.3, bounce: 0 }` | toggles, icon swaps, small state changes |
| enter | `{ type: "spring", duration: 0.45, bounce: 0 }` | panels and cards landing |
| snappy (physics) | `{ stiffness: 300, damping: 30 }` | buttons, chips, navigation items |
| release (drag) | `{ stiffness: 200, damping: 20, restDelta: 0.001 }` | after a drag, momentum feel |
| playful | `{ type: "spring", duration: 0.5, bounce: 0.2 }` | celebrations, onboarding, kids contexts |

`bounce: 0` is the production default; any bounce on dropdowns, menus, toggles, dialogs or settings panels is a finding. Springs keep velocity when interrupted, which makes them right for gestures and pointer-tracked values (`useSpring` for a value that should glide rather than snap). Decorative pointer tracking is fine on a marketing page and wrong on a functional chart.

## Recipes

**Enter and exit**

- Enter: opacity 0 to 1 plus `translateY(8px)` to 0 with `--ease-out`. Add `blur(4px)` to 0 selectively (a hero, a dialog) for a "coming into focus" feel; blur on every entering block is a tell.
- Exit: shorter (about 150 ms) and smaller (`translateY(-8px)` to `-12px`), opacity to 0. Remove instantly when motion adds no information, when the interaction repeats often, or under reduced motion. A full directional exit is right only when spatial context matters (a card returning to its list, a drawer closing).
- Delayed sequences use `animation-fill-mode: backwards` (or `both`) so elements do not flash at full opacity before their delay starts.
- Entering without JavaScript: `@starting-style` inside the element's transition; fall back to a `data-mounted` attribute set after mount.

```css
.toast {
  opacity: 1; transform: translateY(0);
  transition: opacity var(--dur-slow) var(--ease-out), transform var(--dur-slow) var(--ease-out);
  @starting-style { opacity: 0; transform: translateY(100%); }
}
```

- Percentage translates are relative to the element itself: `translateY(100%)` hides a drawer or toast by its own height, whatever its size.

**Press feedback**

```css
.button { transition: scale var(--dur-fast) var(--ease-out); }
.button:active:not(:disabled) { scale: var(--scale-press); }
```

Use one press scale across the product, never below 0.95; give the button component a `static` option that turns it off where movement distracts.

**Contextual icon swap** (copy to check, play to pause): cross-fade opacity, `scale(0.25)` to 1 and `blur(4px)` to 0 with the `ui` spring. Without a motion library, keep both icons in the DOM (one absolutely positioned over the other) and cross-fade with `--ease-icon` over 300 ms, so both enter and exit animate with no dependency. Stateful toggles skip the animation on first render (presence components: `initial={false}`), except intentional page entrances.

**Origin-aware popovers:** dropdowns, popovers and tooltips scale from their trigger (`transform-origin` from the component library's anchor variable, for example `var(--transform-origin)`), starting at about `scale(0.97)` with opacity. Dialogs are not anchored and stay centred.

**Tooltips:** the first tooltip in a group waits (about 800 ms on hover, immediately on keyboard focus) and animates in about 125 ms; once one is open, neighbouring tooltips open instantly with no animation (`[data-instant] { transition-duration: 0ms; }`).

**Clip-path reveals:** `clip-path: inset(...)` animates without layout shift or extra DOM. Image reveal from `inset(0 0 100% 0)` to `inset(0)`. Tabs with perfect colour changes: duplicate the tab list styled as active and clip it to the active tab. Hold-to-delete: an overlay goes from `inset(0 100% 0 0)` to `inset(0)` over 2 s linear while pressed and snaps back in 200 ms `--ease-out` on release. Comparison sliders clip the top image by the drag position.

**Blur as a bridge:** when a cross-fade shows two distinct objects overlapping, a `blur(2px)` during the transition merges them into one perceived change. Keep blur under 20 px; heavy blur is expensive, especially in Safari.

**Gradients:** interpolate in OKLCH (`linear-gradient(in oklch, ...)`) to avoid muddy midpoints; animate `background-position`, opacity or an overlay, never the colour stops.

**Asymmetric timing:** slow where the user is deciding (hold-to-confirm), fast where the system responds (release, dismissal).

## Gestures

- **Momentum dismissal:** compute velocity (`|distance| / elapsed ms`); dismiss when it exceeds about 0.11 px/ms or the distance passes the threshold. A quick flick must be enough. In declarative libraries combine offset and velocity on drag end (for example offset over 120 px or velocity over 500 px/s); never infer intent from velocity alone.
- **Damping at boundaries:** past a boundary, movement shrinks progressively (friction), never a hard wall.
- **Pointer capture** once dragging starts, so the drag continues outside the element; ignore extra touch points after the drag begins so switching fingers does not jump.
- Every drag interaction needs a non-drag alternative (accessibility rule in `ui-craft-rules`). Test drag and swipe on a real touch device.

## Performance

The question here is never "does it look right?" but "does each frame finish in time?". Two habits fail most often: concluding "it's smooth" on a fast laptop (the bar is a mid-range phone), and sprinkling `will-change` instead of naming the cause.

**Frame budget:** 16.7 ms per frame at 60 Hz, about 8 ms at 120 Hz (most phones and many laptops); design against the smaller number. One layout recalculation on a complex page can take over 100 ms, which is a dozen dropped frames, not one.

**What you animate.** Each property enters the rendering pipeline at a different step, and the cost differs by an order of magnitude:

| Tier | Properties | Cost |
|---|---|---|
| composite only | `transform`, `opacity`; in current engines also `filter`, `clip-path`, `background-color` (test across browsers, support is uneven) | cheapest, promoted to its own layer |
| paint and composite | `box-shadow`, `border-radius`, `color` | no re-measuring, but a repaint every frame |
| layout, paint and composite | `width`, `height`, `padding`, `margin`, `top`, `left`, `border-width`, `font-size` | most expensive; one growing element moves everything around it |

| Instead of | Animate |
|---|---|
| `width`, `height` or `padding` to grow or shrink | `scale()` |
| `top`, `left` or `margin` to move | `translate()` (percentages are relative to the element's own size) |
| `display` or `visibility` swaps | `opacity` |
| `box-shadow` | `filter: drop-shadow(...)`, or the opacity of a pre-shadowed layer |

A layout animation does not always drop frames (an absolutely positioned element with few children can be cheap), but `padding` and `scale()` look the same and only one of them cannot regress on a slower device: pick the one with no downside. Layout properties also move the wrong things: animating a sidebar's `margin-left` re-lays out the whole page beside it on every frame, `translateX` does not. An accordion's `height` is the tolerated exception (no transform equivalent): keep it short and measure the content height rather than animating to `auto`.

**Where it runs.** JavaScript always runs on the main thread, so a rAF-driven animation competes with everything else the page does.

| Driver | Thread |
|---|---|
| JS plus `requestAnimationFrame` (timeline libraries, declarative component animations) | main thread, always |
| Web Animations API (`element.animate()`, and libraries that hand off to it) | can run off the main thread |
| CSS transitions and keyframes | can run off the main thread |

- Watch for motion that plays while the page is busy: route changes, tab indicators during navigation, anything alongside data fetching or hydration. Move that motion to CSS or WAAPI; a shared-layout animation that stutters while the next page loads is the classic case.
- A declarative library's shorthand props (`x`, `y`, `scale`, `rotate`) are implemented with CSS variables, and animated variables are not accelerated; animate the full `transform` string (`animate={{ transform: "translateX(100px)" }}`) when the motion must survive a busy main thread. Keep the shorthands by default; they read better.
- Acceleration is progressive enhancement that browsers may decline (some engines have not accelerated percentage transforms). That is not a reason to drop `translateY(100%)` for elements of unknown size: correctness beats a best-effort optimisation.
- Predetermined motion runs best as CSS or WAAPI:

```js
el.animate([{ clipPath: "inset(0 0 100% 0)" }, { clipPath: "inset(0 0 0 0)" }],
           { duration: 600, fill: "forwards", easing: "cubic-bezier(0.77, 0, 0.175, 1)" });
```

**Choosing the driver: the cheapest that works.** Walk down and stop at the first that fits: a CSS transition (hover, press, a class or attribute toggle), `@starting-style` (entry on mount without JS state), a CSS animation (predetermined motion that must stay smooth while the page is busy), WAAPI (programmatic control without a library), the declarative library (springs, layout animations, exit animations, gesture-driven values). When the task needs a component rather than an animation (a toast, a drawer, a command menu, a dropdown), start from the project's accessible headless component instead of hand-rolling one.

**Per-frame component renders.** Animation libraries animate outside the component render cycle. The trap is a hand-rolled animation that sets component state every frame: the render alone blows the budget. Look for state updates inside rAF, `pointermove`, `scroll` and drag handlers, and write to the element instead (`ref.current.style.transform = ...`, or a motion value's `set()`).

**Two traps that look correct**, both using `transform`:

- **Inherited CSS variables.** A drag distance written to a variable on a parent (`--swipe-amount`) that a child's `translateY()` reads recalculates styles for every descendant, every frame; a drawer that got laggy once it held about 20 items with no re-renders involved is the typical symptom. Suspect it whenever a transform animation degrades as content grows, and set `transform` on the moving element directly.
- **Blur.** `filter: blur()` gets expensive fast, especially in Safari: keep animated blur under 20 px; 2 to 5 px is enough to soften a cross-fade.

**`will-change` discipline.** A browser can hand an animation from CPU to GPU mid-flight, which can shift the element by a pixel at the start or end; `will-change: transform` promotes it up front. Add it only after you see that shift or have measured dropped frames: browsers already promote elements animating `transform` or `opacity`, so on the common path it does nothing, and every promoted layer costs GPU memory. Put it on the animating element only (never `*` or a large container), remove it when set from script after the animation, and test on a low-end device beyond about 10 promoted layers. It earns its place on an expensive paint, such as a large blurred element; keep that layer small.

**Never drive animation from `window` scroll listeners;** use `IntersectionObserver`, scroll-driven CSS or a scroll-trigger library. Pause or stop animations that are off-screen or in a hidden tab (`document.visibilityState`).

**Diagnosing jank.** First list every animation in scope with its driver, its real properties (expand `transition: all` and library shorthands) and what else happens while it plays. Then work down this list, ordered by how often each is the cause:

1. Which properties animate? Layout properties first, then `box-shadow` and `border-radius` (they do not look like layout and are easy to miss).
2. Does the jank coincide with a busy page (navigation, fetching, hydration, a long task)? Move it to CSS or WAAPI.
3. Does the component re-render every frame?
4. Does it get worse as content grows? An inherited CSS variable, or too many nodes animating at once.
5. Is a CSS variable animated at all, directly or through library shorthands?
6. Any animated `blur()` above 20 px?
7. Still shifting or stuttering? Now add `will-change: transform` to the animating element.

Confirm with a recording, not by feel: the browser's Performance panel for dropped frames and long tasks, the Animations panel to slow motion down, and a real mid-range phone over remote debugging (CPU throttling models a slow CPU, not a weak GPU or a small memory budget). Report each finding as `element, file:line / cause (from the list) / before / after / verified: from code | needs a device recording`, ordered by cost: layout before paint, busy main thread before idle.

## Reduced motion

New code makes motion opt-in:

```css
.card { /* static styles */ }
@media (prefers-reduced-motion: no-preference) {
  .card { transition: transform var(--dur-normal) var(--ease-out); }
}
```

Existing code bases without that structure get a global fallback (0.01 ms rather than `none`, so `animationend` and `transitionend` still fire and waiting code does not hang):

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

| Disable entirely | Replace | Keep |
|---|---|---|
| parallax, autoplaying video and looping decoration, spinning and large movement across the screen | slide, scale and zoom with an opacity cross-fade of 200 ms or less; smooth scroll with an instant jump; auto-rotating carousels start paused | spinners and progress, instant hover and focus changes, brief functional feedback |

- Reduced means gentler, not zero: keep opacity and colour transitions that aid comprehension.
- The test for functional motion: does removing it break the user's understanding of what happened? If yes, it needs a non-motion alternative (instant state change plus a static cue).
- In JavaScript: `matchMedia("(prefers-reduced-motion: reduce)")` or the library's reduced-motion hook; set movement distances to 0 and keep opacity.
- Vestibular triggers (zoom, spin, parallax, large-scale movement) appear only when the design genuinely calls for them and always behind the preference.
- Anything that moves for more than 5 s needs a visible pause control (`ui-craft-rules`, accessibility).

## Creation gotchas

Check generated motion against every item before presenting it.

- **Motion that should not exist:** decorative motion added "for polish"; animation on high-frequency or keyboard-initiated actions; looping attention-seekers (pulsing dots, glowing rings, breathing CTAs) unless explicitly requested.
- **Wrong defaults:** `scale(0)` starts; bare `ease` or `ease-in-out` on deliberate motion; equal-weight enter and exit; one duration for everything; ignored `transform-origin`.
- **Performance:** layout properties animated; `will-change` sprinkled everywhere; keyframes on anything the user can re-trigger quickly.
- **Accessibility:** no reduced-motion path in the same code; casual vestibular triggers; motion as the only feedback channel.
- **Context blindness:** one lens applied everywhere (sub-300 ms restraint in a kids app, elastic play in a banking dashboard); ignoring the project's established motion language.
