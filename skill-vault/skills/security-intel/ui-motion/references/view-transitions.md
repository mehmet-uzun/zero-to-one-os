# View transitions

The browser's View Transition API snapshots the old and new UI and animates between them; unsupported browsers simply skip the animation. Plain pages call `document.startViewTransition(update)` (same-document) or opt in with `@view-transition { navigation: auto; }` (cross-document). React exposes a declarative `<ViewTransition>` component.

**Availability flag:** React's `<ViewTransition>` and `addTransitionType` are experimental: available in React canary builds, which some app-router frameworks bundle internally (do not install canary on top of them); outside such a framework they require `react@canary` and `react-dom@canary`. Browser support at the time of the source: Chromium 125+, Firefox 144+, Safari 18.2+. State this requirement before using it and check current support.

## When a view transition earns its place

Every transition communicates a spatial relationship or continuity; if you cannot say what it communicates, do not add it. Implement every pattern that applies, in this order:

| Priority | Pattern | Communicates |
|---|---|---|
| 1 | shared element (`name`) | same thing, going deeper |
| 2 | suspense reveal | data arrived |
| 3 | list identity (per-item `key`) | same items, new arrangement |
| 4 | state change (`enter`/`exit`) | something appeared or disappeared |
| 5 | route change | going to a new place |

| Context | Animation |
|---|---|
| hierarchical navigation (list to detail) | type-keyed directional slide (`nav-forward`, `nav-back`) |
| ordered sequences (next/previous photo, pagination) | directional slide by position |
| lateral navigation (tab to tab) | cross-fade or none; a slide falsely implies depth |
| suspense reveal | simple `enter`/`exit` strings |
| background revalidation | none (`default="none"`) |

## React rules

- Only `startTransition`, `useDeferredValue` or `Suspense` activate view transitions; a plain `setState` does not animate. Never call `document.startViewTransition` yourself under React.
- **Placement:** a `<ViewTransition>` activates enter and exit only when it comes before any DOM node in its subtree; a wrapper `<div>` around it suppresses them. Avoid wrapper elements between a list and its per-item transitions.
- Props take `"auto"` (browser cross-fade), `"none"`, a CSS class name, or a map by transition type with a `default` key (TypeScript requires it). `enter` and `exit` need not be symmetric.
- **Use `default="none"` deliberately** on named and page-level transitions, or every transition (suspense resolves, deferred updates, revalidations) fires a cross-fade. It also disables `update` and `share`: keyed list items and displaced siblings that should glide stay bare or set `update="auto"`.
- **Shared elements:** the same `name` on one unmounting and one mounting boundary within the same transition morphs between them. Names are unique on screen (`photo-${id}`); a reusable component rendered in both a popover and the page mounts the name twice and breaks the morph, so make the name conditional or move it to the consumer. If the incoming content suspends, only its fallback exists for that update and the morph cannot pair.
- **Two silent failures:** (1) `default="none"` without an explicit `share` resolves share to none; (2) a type-keyed `share` where the navigation never adds that type resolves to the map's default. Every link that should morph adds the type (`addTransitionType`, or the framework link's transition-type prop).
- `share` wins over `enter`/`exit`; walk every navigation path and decide what happens when no pair forms (the target page lacks the name). Never pair shared morphs with a fade-out exit; use a directional slide.
- Browser Back and `router.back()` carry no transition types: typed directional slides fall back to the default (untyped shared morphs still run). Use explicit pushes when the direction matters.
- Types exist during the navigation, not during later suspense reveals (separate transitions): type maps for page enter and exit, plain strings for suspense reveals.
- A parent that mounts or unmounts as one unit animates alone; nested boundaries inside it do not fire their own enter and exit (they do inside a persistent parent).
- Compose list identity and shared elements with two nested boundaries: the outer keyed by item for reorder and enter, the inner named for the cross-route morph.
- Force a re-enter by changing the boundary's `key`; around `Suspense` that remounts and refetches.
- Put directional page transitions in page components, not layouts.

## CSS

```css
::view-transition-old(.slide-out) { animation: 180ms var(--ease-out) both slide-to-left; }
::view-transition-new(.slide-in)  { animation: 240ms var(--ease-out) both slide-from-right; }
@keyframes slide-to-left    { to   { transform: translateX(-24px); opacity: 0; } }
@keyframes slide-from-right { from { transform: translateX(24px);  opacity: 0; } }

@media (prefers-reduced-motion: reduce) {
  ::view-transition-old(*),
  ::view-transition-new(*),
  ::view-transition-group(*) {
    animation-duration: 0s !important;
    animation-delay: 0s !important;
  }
}
```

Pseudo-elements: `::view-transition-old(...)` (outgoing snapshot), `::view-transition-new(...)` (incoming), `::view-transition-group(...)` (container), `::view-transition-image-pair(...)`.

## Timing

| Interaction | Duration |
|---|---|
| direct toggle (expand, collapse) | 100-200 ms |
| route slide | 150-250 ms |
| suspense reveal (skeleton to content) | 200-400 ms |
| shared-element morph | 300-500 ms |

## Verify

Exercise every navigation path that should animate: forward link, back button, deep link, a link without the transition type, a page where the shared name is missing. Confirm each path does what you decided, and that reduced motion turns them all into instant swaps.
