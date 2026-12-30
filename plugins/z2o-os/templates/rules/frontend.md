---
# am-template: frontend@1
paths:
  - "**/*.{css,scss,html,js,ts,tsx,jsx}"
---
# Frontend
- CSS `url()` resolves relative to the stylesheet, not the page: from `assets/css/fonts.css` write `url("../fonts/x.woff2")`. Prove every font face loaded with `document.fonts.check('700 100px "Family"')` or by counting the woff2 requests; `font-display: swap` hides a face that failed.
- Write `minmax(min(Npx, 100%), 1fr)` instead of `minmax(Npx, 1fr)` inside `repeat(auto-fit|auto-fill, ...)`. Test overflow at least at 320, 360, 390, 768 and 1440 px and name the overflowing element (`getBoundingClientRect().right > clientWidth`).
- In `requestAnimationFrame`, tie speed to elapsed time, not to frames: `dt = (ts - last) / (1000 / 60)` with an upper bound on `dt`. Simulations take a fixed step (carry loop, at most 4 steps per frame); reset `last` and `carry` when page visibility changes. Otherwise a 120 Hz screen runs twice as fast.
- The end of a color ramp that carries meaning must not match the background: give what has to stay visible a floor, `ramp(Math.max(COLD, t))`.
- Prove a visual claim with screenshots and measurements (60 and 120 Hz, narrow and wide viewport); "looks fine" is not evidence. The gated pass is the z2o-os `ui-quality-loop` workflow (viewport matrix, failed font faces, overflow, axe, Lighthouse).
