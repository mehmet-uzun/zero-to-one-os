# Reading mode: viewport-flow alternative

Use only when the deck is read on varied screens (phones, narrow windows) rather than presented. The default fixed 1920x1080 stage with `fit()` guarantees identical layout everywhere and in PDF; reading mode trades that for reflow.

Rules for every slide in this mode:

- `.slide { height: 100vh; height: 100dvh; overflow: hidden; }` with `scroll-snap-type: y mandatory` on `html`.
- All type and spacing through `clamp()`: `--title-size: clamp(1.5rem, 5vw, 4rem); --body-size: clamp(0.75rem, 1.5vw, 1.125rem); --slide-padding: clamp(1rem, 4vw, 4rem);`.
- Images: `max-height: min(50vh, 400px); object-fit: contain`. Grids: `repeat(auto-fit, minmax(min(100%, 250px), 1fr))`.
- Short-height breakpoints at 700, 600 and 500 px that shrink padding and title size and hide decorative elements.
- Content that does not fit moves to another slide; no scrollbars inside a slide.
- Never write `-clamp(...)` or `-min(...)`: browsers ignore it silently. Write `calc(-1 * clamp(...))`.
- Validate at 1920x1080, 1280x720, 768x1024, 375x667 and 667x375.
- Keep `@media (prefers-reduced-motion: reduce)` handling.
