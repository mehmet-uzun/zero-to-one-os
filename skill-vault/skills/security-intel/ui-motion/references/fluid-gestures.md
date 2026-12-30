# Fluid gestures

Anything a finger or pointer moves directly (drag, swipe, sheets, drawers, carousels, flick to dismiss, pull to refresh) feels physical when four things hold: motion starts from the current on-screen value, inherits the pointer's velocity, projects momentum forward, and can be grabbed and reversed at any instant. Springs make all four natural because they retarget from the current value and carry velocity.

This file covers web implementation with Pointer Events, `requestAnimationFrame`, CSS and a declarative motion library. Predetermined enter and exit motion uses [tokens-and-recipes.md](tokens-and-recipes.md); library specifics live in [declarative-library.md](declarative-library.md); React Native implementation lives in `mobile-app-ui` (`references/react-native-motion.md`).

## 1. Respond instantly

Lag is where directness collapses; response is the floor everything else stands on.

- **Feedback on pointer-down, commit on pointer-up.** A control that only changes on `click` answers when the finger leaves, which reads as lag even at 0 ms.
- **Audit every latency on the input path:** debounces, artificial timers, waiting for `transitionend` before accepting input, and the legacy tap delay (`touch-action: manipulation` on tappable elements removes it).
- **Feedback is continuous during the interaction,** not only at its end. A drawer, slider or sheet moves 1:1 with the pointer the whole way; never animate only once the gesture completes.

```css
.control:active { scale: var(--scale-press); transition: scale 100ms var(--ease-out); }
```

## 2. Direct manipulation: 1:1 tracking

Touch and content move together.

- **Respect the grab offset.** Store where inside the element the pointer landed; snapping the element's centre to the pointer breaks the illusion at once.
- **Capture the pointer** on `pointerdown` (`setPointerCapture`) so tracking continues outside the element's bounds; ignore extra pointers once a drag has started so switching fingers does not jump.
- **Keep a short history** of the last few `pointermove` samples (position and timestamp); the release velocity comes from it, and the last pair alone is noisy.
- **Write the transform on the element directly** inside `requestAnimationFrame`; never route per-frame values through component state or a parent CSS variable ([tokens-and-recipes.md, Performance](tokens-and-recipes.md#performance)).

```js
let start = 0, offset = 0, samples = [], latestY = 0, frame = 0;
el.addEventListener("pointerdown", (e) => {
  el.setPointerCapture(e.pointerId);
  start = e.clientY;
  offset = currentY(el);                  // live on-screen value, see section 3
  samples = [{ y: e.clientY, t: e.timeStamp }];
});
el.addEventListener("pointermove", (e) => {
  if (!el.hasPointerCapture(e.pointerId)) return;
  samples.push({ y: e.clientY, t: e.timeStamp }); samples = samples.slice(-5);
  latestY = offset + (e.clientY - start);
  if (!frame) frame = requestAnimationFrame(() => {   // at most one write per frame
    frame = 0; el.style.transform = `translateY(${latestY}px)`;
  });
});
function releaseVelocity() {               // px/s from the first and last kept samples
  const a = samples[0], b = samples[samples.length - 1];
  return b.t > a.t ? ((b.y - a.y) / (b.t - a.t)) * 1000 : 0;
}
```

## 3. Interruptibility

The thought and the gesture happen in parallel: the user must be able to grab a moving element mid-flight and reverse it without waiting. A closing sheet that is grabbed again follows the finger; it does not finish closing first.

- **Never lock out input during a transition.**
- **Start every new animation from the presentation value,** never the target value. Read the live transform (`new DOMMatrix(getComputedStyle(el).transform).m42` for `translateY`, or the library's motion value) and continue from there; starting from the logical value causes a visible jump.
- **No CSS transitions or `@keyframes` for gesture-driven elements:** they cannot be grabbed and reversed smoothly. Use a spring (the declarative library, or a small integrator in a rAF loop).
- **Blend velocity on reversal.** Replacing one animation with another at a reversal creates a velocity discontinuity (a "brick wall"); retarget a spring that keeps its current velocity instead.
- **Decompose 2D motion into independent X and Y springs.** One spring on the 2D distance desyncs when the axes have different velocities.

## 4. Springs: damping ratio and response

Treat animation as a conversation with the object: new input changes the target and the motion stays continuous. Reason with two designer-friendly parameters instead of mass, stiffness and damping:

- **Damping ratio** controls overshoot: `1.0` is critically damped (no bounce, smooth settle); below `1.0` overshoots and oscillates; lower is bouncier.
- **Response** is how quickly the value approaches the target, in seconds; lower is snappier. It is not a duration: a spring's settle time emerges from its parameters.

Default to damping `1.0`. Use about `0.8` only when the gesture itself carried momentum (a flick, a throw, a drag release): overshoot on a menu that faded in feels wrong, overshoot on a card you flicked feels right.

| Interaction | Damping ratio | Response |
|---|---|---|
| Move or reposition (a floating player, a picture-in-picture window) | 1.0 | 0.4 |
| Rotation | 0.8 | 0.4 |
| Drawer or sheet | 0.8 | 0.3 |

**Mapping to web libraries.** A declarative library's `{ type: "spring", bounce, duration }` maps closely: `bounce: 0` is damping 1.0, a small bounce (about 0.2) approximates 0.8, and `duration` plays the role of response. For a library that wants physics constants, convert with `omega = 2 * PI / response`, `stiffness = mass * omega^2`, `damping = 2 * dampingRatio * mass * omega` (mass 1 unless the library needs otherwise). The house presets in [tokens-and-recipes.md](tokens-and-recipes.md#springs) stay the defaults for non-gesture UI.

```js
animate(el, { y: 0 },      { type: "spring", bounce: 0,   duration: 0.4 });            // settle, no overshoot
animate(el, { y: target }, { type: "spring", bounce: 0.2, duration: 0.4, velocity });  // after a flick only
```

## 5. Velocity handoff

When the gesture ends, the animation continues at the pointer's exact velocity so there is no seam between dragging and animating. This is the detail that most separates fluid from merely fine.

- Pass the release velocity as the spring's initial velocity.
- Some spring APIs want a **relative** velocity, normalised by the remaining distance: `relativeVelocity = gestureVelocity / (targetValue - currentValue)`. Element at `y = 50`, target `y = 150` (100 px to go), pointer at 50 px/s: initial velocity `50 / 100 = 0.5`.
- Libraries that take absolute velocity in px/s get the raw value.
- **Decide commit or reverse from the velocity's sign at release,** not from position alone; a quick flick back toward the start cancels even past the halfway point. Combine with the dismissal thresholds in [tokens-and-recipes.md, Gestures](tokens-and-recipes.md#gestures).

## 6. Momentum projection

Animate to where the gesture is going, not to the nearest boundary from the release point: project the resting position from the velocity (like scroll deceleration), snap to the target nearest that projection, then hand off the velocity.

```js
// decelerationRate about 0.998 for a normal scroll feel, 0.99 for snappier
function project(initialVelocity /* px/s */, decelerationRate = 0.998) {
  return ((initialVelocity / 1000) * decelerationRate) / (1 - decelerationRate);
}
const projectedEnd = currentPosition + project(releaseVelocity);
const target = nearestSnapPoint(projectedEnd);
animateSpringTo(target, { velocity: releaseVelocity });   // section 5
```

For scale: a release at 1000 px/s projects about 499 px with 0.998 and about 99 px with 0.99. This exponential-decay form is what good sheets and carousels use; the textbook `v^2 / (2 * deceleration)` is not. For a carousel that is native scroll rather than a custom gesture, prefer `scroll-snap-type: x mandatory` on the track and `scroll-snap-align: start` on slides: the browser's own physics beat a hand-rolled spring.

## 7. Spatial consistency

If something disappears one way, it comes back from where it went.

- **Enter and exit along the same path.** A panel that slides in from the right dismisses to the right; in from the right and out through the bottom reads as two unrelated objects.
- **Anchor to the source:** menus, popovers and sheets originate at their trigger (origin rules in [tokens-and-recipes.md](tokens-and-recipes.md#recipes)).
- **Mirror the curve on scrubbed or reversible paths.** When the user drives a transition back and forth (a drawer dragged open and closed, a progress-linked toggle), the return path is the outbound path played backwards: the time-reversed curve of `cubic-bezier(x1, y1, x2, y2)` is `cubic-bezier(1 - x2, 1 - y2, 1 - x1, 1 - y1)`. A discrete exit the system plays on its own keeps the out-family exit from the token set.

## 8. Hint in the direction of the gesture

People predict the end state from the trajectory, so the in-between frames should already point at the outcome rather than interpolate blindly. Grow a panel up and out toward the finger; derive the dragged card's opacity or scale from its distance to the dismissal threshold so the frames say "this will close" before release.

## 9. Rubber-banding

At an edge, resist progressively instead of stopping hard. A hard stop reads as frozen; rising resistance reads as responsive with nothing more to show.

```js
// the further past the bound, the less the element follows
function rubberband(overshoot, dimension, constant = 0.55) {
  return (overshoot * dimension * constant) / (dimension + constant * Math.abs(overshoot));
}
```

For scale: 100 px of overshoot on an 800 px sheet moves it about 51 px. Apply the sign of the overshoot to the result, and settle back with a damping-1.0 spring on release.

## 10. Gesture feel checklist

- **Tap:** highlight on touch-down, commit on touch-up; about 10 px of hysteresis and hit padding around the target; dragging away cancels, dragging back re-arms.
- **Drag and swipe:** require a small movement threshold (about 10 px) before committing to a direction, then track 1:1.
- **Recognise all plausible gestures in parallel from the first move,** then cancel the losers once intent is clear. Avoid recognisers that only report a final "swiped" event: they throw away the continuous tracking feedback needs.
- **Minimise disambiguation delays.** Double-tap detection delays every single tap; pay that cost only where a double tap really exists.
- **Declare axis ownership with `touch-action`:** `pan-y` on a horizontal carousel (the browser keeps vertical scrolling), `pan-x` on a vertical sheet handle, `none` only on a surface that handles every axis, or the user cannot scroll past it.
- Every drag has a non-drag alternative (button, menu); this is an accessibility requirement in `ui-craft-rules`.

## 11. Frame-level smoothness

Smoothness is about what is in the frames, not only the frame rate.

- Keep the per-frame positional change small enough that motion does not strobe; very fast travel reads better with a subtle motion blur or stretch that encodes speed than as a hard, sharp streak.
- `requestAnimationFrame` is the display-synced clock; animate compositor-friendly properties only and follow the `will-change` discipline in [tokens-and-recipes.md, Performance](tokens-and-recipes.md#performance).

## 12. Multimodal feedback

Three rules when motion is combined with sound or vibration:

1. **Causality:** it is obvious what caused the feedback. Fire it on the causal event (the toggle flipping, the item snapping home) and match its character to the action's physicality.
2. **Harmony:** visual, sound and vibration land on the same frame; a transition that lags the vibration destroys the illusion. On the web the Vibration API (`navigator.vibrate`) is not implemented by every mobile browser, so it is a bonus, never the only cue.
3. **Utility:** only meaningful moments (success, error, commit, snap) get it. Feedback on everything trains people to ignore all of it.

## 13. Reduced motion and related preferences

Reduced motion means a gentler, non-vestibular equivalent, not no feedback.

- `prefers-reduced-motion: reduce`: replace slides, springs and parallax with short opacity cross-fades or instant state changes; drop overshoot. Keep 1:1 tracking under the finger (the user drives it), but shorten or remove the travel after release.
- `prefers-reduced-transparency` and `prefers-contrast` change translucent surfaces; those rules live in `ui-craft-rules` (surfaces, materials).
- Avoid full-viewport moving backgrounds, slow looping oscillation near 0.2 Hz (one cycle per 5 s) and abrupt brightness jumps (ease light and dark theme changes). Make large moving objects semi-transparent while they travel, and fade big surfaces out during a large reposition and back in once settled.

```css
@media (prefers-reduced-motion: reduce) {
  .sheet { transition: opacity 200ms ease; transform: none !important; }
}
```

## Quick reference

| Need | Technique | Value |
|---|---|---|
| Default UI spring | critically damped, no overshoot | damping 1.0, response 0.3 to 0.4 |
| Momentum or flick spring | slightly under-damped | damping about 0.8, response 0.3 to 0.4 |
| Gesture to spring velocity | hand off the release velocity | `gestureVelocity / (target - current)` when normalised |
| Flick landing point | project momentum | `current + (v / 1000) * d / (1 - d)`, `d` about 0.998 |
| Interrupt cleanly | start from the presentation value | read the live on-screen transform |
| No reversal "brick wall" | carry velocity through the retarget | spring that keeps velocity |
| Reversible path | mirror the curve | `(1 - x2, 1 - y2, 1 - x1, 1 - y1)` |
| Commit or reverse | velocity sign at release | not position alone |
| 1:1 drag | Pointer Events plus capture | respect the grab offset |
| Feedback | on pointer-down, continuous | never only at the end |
| Boundary | rubber-band | progressive resistance, constant 0.55 |
| Reduced motion | cross-fade instead of slide or spring | `@media (prefers-reduced-motion: reduce)` |

## Verification

- Grab the element mid-animation: it continues from where the eye last saw it, no jump.
- Flick fast over a short distance: it commits; drag slowly over a long distance and release: it returns. Reverse direction just before release: it follows the reversal.
- Drag past every boundary: resistance rises, and the release settles without a hard stop.
- Rapidly repeat open and close: no queued animations, no locked input.
- Reduced motion emulated: no travel or overshoot after release, every state still reachable.
- Gestures checked on a real touch device; emulation does not reproduce touch feel. If that was not possible, write "Not verified on device".
