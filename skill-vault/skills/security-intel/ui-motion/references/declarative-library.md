# Declarative motion library (React)

Patterns for the declarative React motion library (the `motion` package, imported from `motion/react`; older projects use `framer-motion`). Import from whichever package `package.json` already has; if both exist, follow the imports the component's neighbours use; never mix the two in one tree, and never add the library just for an effect CSS can do.

## Ground rules

- Token values come from one shared module (`motionTokens` for durations, easings, distances, scales; `springs` for spring presets). No inline durations or spring constants in components.
- Files that import the library are client components (`"use client"` in server-component frameworks); keep animated parts as small client leaves and render static layout on the server.
- **Server rendering:** the `initial` state must match what the server rendered, or hydration warns and content flashes. Either render the visible state first and animate only after mount, or wrap the element in a presence component that animates on later changes.
- Never read `window` or `navigator` at module level; guard with `typeof window !== "undefined"`.
- **Continuous values** (pointer position, scroll progress, drag offset, magnetic hover) live in motion values (`useMotionValue`, `useTransform`, `useScroll`, `useSpring`), never in `useState`; state re-renders the tree every frame and collapses on mobile.
- Shorthand transform props (`x`, `y`, `scale`) run on the main thread; for motion that plays while the page is busy loading, animate a full `transform` string or use CSS.

## Reduced motion

```tsx
"use client"
import { useReducedMotion } from "motion/react"

export function useSafeMotion(distance = 16) {
  const reduce = useReducedMotion()
  return {
    initial: { opacity: 0, y: reduce ? 0 : distance },
    animate: { opacity: 1, y: 0 },
    exit:    { opacity: 0, y: reduce ? 0 : -distance },
  }
}
```

Under reduced motion: no transforms, opacity fades of 0.2 s or less. Optionally skip non-essential animation on low-end devices (`navigator.hardwareConcurrency <= 4`, guarded), but the reduced-motion preference always wins.

## Presence contract

Exit animations fire only when all three hold; miss one and the exit silently fails:

1. The presence component wraps the conditional render.
2. The direct child has a stable `key`.
3. The child defines `exit` alongside `initial` and `animate`.

| Mode | Use |
|---|---|
| `wait` | page transitions and content swaps: the enter waits for the exit |
| `sync` | stacked notifications, list items where overlap is fine |
| `popLayout` | items removed from a reflowing list |

`initial={false}` on the presence component skips the enter animation on first render for stateful elements (icon swaps, toggles, tabs); do not use it where the first render is the intended entrance.

## Layout animations

- `layout` animates an element's own size or position change; `layoutId` links two different elements so one morphs into the other (thumbnail to detail).
- Use `layout` only on small, isolated subtrees (roughly five children or fewer, shallow DOM); for large lists use `mode="popLayout"` or explicit transforms. Never wrap static content in `layout` "for safety"; it costs measurement work.
- `layout="position"` on text inside an expanding container stops the text reflow from animating.
- Keep `layoutId` elements outside presence components, or their enter and exit opacity will fight the morph.

## Lists and stagger

- `staggerChildren` between 0.05 and 0.10 s; below feels mechanical, above sluggish. Parent variants and children must live in the same client component tree.
- Stagger only infrequent entrances; never two staggered lists in one view, never on search results, settings or table rows.
- Scroll reveals use `whileInView` with `viewport={{ once: true }}`; repeating on scroll-out distracts.

## Dialogs, toasts, page transitions

- Dialog panels animate opacity plus a small scale (from about 0.95) and `y`; the overlay fades. Focus trap, Escape, scroll lock, `role="dialog"` and `aria-modal` are required (`ui-craft-rules`).
- Toast stacks use `mode="sync"` with `layout` on each toast.
- Page transitions in an app router: a client wrapper keyed by the pathname, `mode="wait"`, a small `y` offset with the normal duration.

## Gestures and drag

- `drag` with `dragConstraints`, `dragElastic` around 0.1 and the `release` spring for momentum.
- Swipe and drag-to-dismiss check offset and velocity together on drag end (for example `info.offset.y > 120 || info.velocity.y > 500`).
- `Reorder.Group` and `Reorder.Item` for drag-to-reorder lists; provide buttons as the non-drag alternative.
- Long-press hooks clear their timer on pointer up and pointer leave.
- Test drag on touch devices, not only with a mouse.

## Sequences and imperative control

- `useAnimate` returns a scope ref and an `animate` function; attach the scope to a mounted element before calling it. Calling `animate()` mid-flight cancels the previous run, so `async`/`await` sequences are interrupt-safe.
- `useMotionValue` plus `useTransform` derive values (opacity from drag offset) without re-rendering.
- `useSpring` smooths pointer-tracked values (stiffness about 300, damping about 30 for a follower).

## SVG and text

- Path drawing: animate `pathLength` from 0 to 1.
- Morphing the `d` attribute requires both paths to have the same command structure; different structures snap instead of interpolating (normalise the paths first, or use a dedicated morph plugin, see `timeline-library.md`).
- Progress rings animate `strokeDashoffset` against the circumference.
- Word-by-word reveals stagger `inline-block` spans at about 0.05 s and keep the full sentence available to assistive technology.
- Counters drive the text content through `animate()` from the core package and return its `stop` for cleanup; use tabular numerals.

## Infinite animation and cleanup

- Infinite animations (shimmer, live indicators) stop when `document.visibilityState === "hidden"` and resume when visible; remove the listener on unmount.
- Every `addEventListener` in an effect has a matching `removeEventListener` in the cleanup; controls are stopped on unmount.
- Motion values are created with hooks inside the component, never with constructors during render.
