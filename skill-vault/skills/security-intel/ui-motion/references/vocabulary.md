# Motion vocabulary

A reverse-lookup glossary: turn a loose description of an effect ("the bouncy thing when a popover opens", "the scroll that resists and snaps back") into the precise term, so the user can ask a designer, an agent or a library for exactly that. This is for naming an effect, not for designing or building it.

## How to answer

1. Read for the sensation, not keywords: people describe what they see or feel ("springy", "slides off", "draws itself in").
2. Lead with the best term in the form `**Term**: one-line definition`. Add one or two close alternates only when they compete, each with one line on how it differs.
3. When nothing matches exactly, name the closest term and say it is an approximation, or describe the effect as a combination of terms ("a stagger of scale-in entrances").
4. Stay inside this glossary; if a concept is missing, say so instead of inventing a term. Expand into how to build it only when asked (then switch to Create mode).

Close pairs worth contrasting when they compete: clip-path versus mask (hard edge versus soft, fadeable edge), pop in versus bounce (one overshoot on entry versus repeated settling), shared element transition versus layout animation (two elements linked across states versus one element animating its own size or position), crossfade versus morph (two things fading in place versus one shape becoming another).

## Entrances and exits

- **Fade in / fade out**: appears or disappears through opacity alone.
- **Slide in**: enters by travelling in from outside the viewport or its container edge.
- **Scale in**: grows from slightly smaller to full size as it appears, usually with a fade.
- **Pop in**: appears with a small overshoot, as if it bounced into place.
- **Reveal**: content is uncovered progressively, usually through a clip-path or mask.
- **Enter / exit**: the motion an element plays when it is added to or removed from the screen.

## Sequencing and timing

- **Keyframes**: fixed points in an animation (0 %, 50 %, 100 %) with the frames between them filled in.
- **Interpolation (tween)**: generating every in-between value from a start to an end value.
- **Stagger**: several items start one after another with a short delay, creating a cascade.
- **Orchestration**: timing several animations so they read as one coordinated motion.
- **Delay** / **duration**: the wait before an animation starts / how long it runs.
- **Fill mode**: whether the first or last frame's styles apply before the start or after the end.
- **Stepped animation**: progress in discrete jumps rather than continuously, like a countdown.

## Movement and transforms

- **Translate**, **scale**, **rotate**: move along an axis, change size, spin around a point.
- **Skew**: slant along an axis, shearing the element out of its rectangle.
- **3D tilt / flip**: rotation in 3D space (`rotateX`, `rotateY`) to add depth.
- **Perspective**: strength of the 3D effect; a lower value exaggerates depth.
- **Transform origin**: the anchor point a scale or rotation grows or spins from.
- **Origin-aware animation**: an element grows out of the control that triggered it instead of from its own centre.

## Transitions between states

- **Crossfade**: one element fades out while another fades in, in the same place.
- **Continuity transition**: a change that visually connects before and after so the user stays oriented, such as one rectangle resizing.
- **Morph**: one shape turns smoothly into another shape.
- **Shared element transition**: an element travels and transforms from one position or view into another, like a thumbnail expanding into a detail card.
- **Layout animation**: an element whose size or position changes animates to the new spot instead of snapping.
- **Accordion / collapse**: a section expands and collapses its height to show or hide content.
- **Direction-aware transition**: content moves one way going forward and the opposite way going back, giving navigation a direction.

## Scroll

- **Scroll reveal**: elements fade or slide into place as they enter the viewport.
- **Scroll-driven animation**: an animation whose progress is tied directly to the scroll position.
- **Scrubbing**: scroll position drives a video or image sequence frame by frame, like a playhead under the hand.
- **Pinning**: a section holds in place while its content advances with the scroll.
- **Parallax**: layers move at different speeds while scrolling, creating depth.
- **Page transition**: motion that plays when navigating from one page or route to another.
- **View transition**: the browser morphs between two states or pages and connects shared elements.

## Feedback and interaction

- **Hover effect**: a visual change when a fine pointer moves over an element.
- **Press / tap feedback**: a small scale-down while pressed, so the control feels physical.
- **Hold to confirm**: a progress fill that completes while the user keeps pressing.
- **Drag**: moving an element by grabbing it, often with momentum on release.
- **Drag to reorder**: dragging list items to rearrange them while the others make room.
- **Swipe to dismiss**: dragging an element off-screen to close it, like a sheet or a toast.
- **Rubber-banding**: resistance and snap-back when dragging past a boundary.
- **Shake / wiggle**: a quick side-to-side jitter that signals an error or a rejected input.
- **Ripple**: a circle expanding from the point of a tap to confirm the press.

## Easing

- **Easing**: how the rate of change speeds up or slows down over an animation.
- **Ease-out**: fast start, slow end; the default for UI and anything answering the user.
- **Ease-in**: slow start, fast end; usually avoided on UI because it feels sluggish.
- **Ease-in-out**: slow, fast, slow; for elements already on screen moving from A to B.
- **Linear**: constant speed; reserved for spinners, progress and marquees.
- **Cubic-bezier**: a custom easing curve defined by two control points.
- **Asymmetric easing**: a curve that accelerates and decelerates at different rates; feels more alive than a symmetric one.

## Springs

- **Spring**: motion driven by simulated physics instead of a fixed duration.
- **Stiffness (tension)**: how strongly the spring pulls toward its target; higher is snappier.
- **Damping**: how quickly the spring settles; lower damping means more bounce. **Damping ratio** expresses it relative to critical damping (1.0 means no overshoot).
- **Response**: how quickly a spring approaches its target, in seconds; a designer-friendly alternative to stiffness.
- **Mass**: how heavy the element feels; more mass is slower and more sluggish.
- **Bounce**: a spring that overshoots and settles, adding playfulness.
- **Perceptual duration**: how long a spring feels finished, although it keeps settling slightly underneath.
- **Momentum**: motion that carries velocity, especially after a drag or an interruption.
- **Momentum projection**: predicting where a flicked element would come to rest and snapping to the nearest target from there.
- **Velocity handoff**: starting the post-release animation at the pointer's exact speed, so dragging and animating have no seam.
- **Interruptible animation**: an animation that can be redirected mid-flight instead of finishing first.

## Looping and ambient motion

- **Marquee**: content scrolling continuously in a loop.
- **Loop**: an animation that repeats a set number of times or forever.
- **Alternate (yoyo)**: a loop that plays forward and then in reverse instead of jumping back to the start.
- **Orbit**: an element travelling in a continuous path around another.
- **Pulse**: a gentle repeating scale or opacity change that draws attention.
- **Float**: a slow, continuous up-and-down drift that makes a static element feel weightless.
- **Idle animation**: subtle motion while an element waits to be used.

## Polish and effects

- **Blur**: a blur filter that softens an element or hides small imperfections in a transition.
- **Clip-path**: clipping an element to a shape; used for reveals, wipes and before/after sliders.
- **Mask**: hiding or revealing parts of an element with a shape or gradient; like clip-path but with soft, fadeable edges.
- **Before / after slider**: a draggable divider that wipes between two overlaid images.
- **Line drawing**: an SVG path that appears to draw itself.
- **Text morph**: text animating character by character when its value changes.
- **Skeleton / shimmer**: a placeholder with a moving sheen while content loads.
- **Number ticker**: digits rolling or counting up to a value.
- **Tabular numbers**: fixed-width digits so changing numbers do not shift sideways.
- **Typewriter**: text appearing one character at a time.
- **Materialise**: a translucent surface arriving by animating its blur and scale together rather than fading in flat.

## Performance

- **Frame rate (fps)**: frames drawn per second; 60 is the baseline, 120 on high-refresh displays.
- **Jank / dropped frame**: visible stutter when the browser misses a frame's deadline.
- **Compositing**: moving or fading an element on its own layer without redoing layout or paint.
- **will-change**: a CSS hint that promotes an element to its own layer ahead of an animation.
- **Layout thrashing**: animating properties such as width, height, top or left that force layout every frame.

## Principles

- **Purposeful animation**: motion that orients, gives feedback or shows a relationship, not decoration.
- **Anticipation**: a small wind-up in the opposite direction before a move.
- **Follow-through**: parts keep moving and settle slightly after the main motion stops, adding weight.
- **Squash and stretch**: deforming an element as it moves to convey weight, speed and flexibility.
- **Perceived performance**: the right motion makes an interface feel faster than it is.
- **Frequency of use**: the more often an animation is seen, the shorter and subtler it should be.
- **Spatial consistency**: an element keeps its identity and position across states, entering and leaving along the same path.
- **Reduced motion**: honouring the user's reduced-motion setting by softening or removing movement.
