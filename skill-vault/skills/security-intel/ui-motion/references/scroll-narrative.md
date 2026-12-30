# Scroll narratives, depth and real-time heroes

Scroll-driven pages treat the scroll position as a timeline. They are the most expensive and most fragile motion to build, so they need a budget, a reason per section and verification at many scroll positions, not two.

## Budget and structure

- **Full cinematic scroll page** (the scroll is the experience, not an enhancement): plan it with [cinematic-scroll-pages.md](cinematic-scroll-pages.md) first. There one page grammar is chosen, variety is the product (four or more device families, never the same one twice in a row, within the grammar's bans), and the plan needs a signature interaction, a fingerprint check against earlier builds and a feeling curve with one designed peak. The budget below is for ordinary pages with scroll effects.
- At most three scroll-pattern families per page (for example: one scrubbed hero, per-word heading reveals, one depth-parallax section), and one primary peak that gets the largest scroll span; the section before the peak is quieter.
- Never the same device twice in a row; a page that applies one device to every section is one section shown five times.
- Every section serves a beat of the visitor's journey; a section that serves none is cut, however good the shot.
- At most one marquee per page. At most two scrubbed-video sections; video is the heaviest thing on the page.
- Content stays readable with scripts disabled: reveals enhance an already-visible default, never gate visibility.
- A dimensional hero (separate background, subject, foreground and atmosphere planes moving at slightly different rates) is a strong premium signal; it still keeps the headline readable and keeps depth in the static composition under reduced motion.
- Generating images or video for these pages through paid services is out of scope here; use supplied assets or clearly labelled placeholders.

## Techniques

- **CSS scroll-driven animations** (`animation-timeline: view()` or `scroll()`) for simple progress-linked effects, with an IntersectionObserver fallback where unsupported (`CSS.supports("animation-timeline", "scroll()")`).
- **Decouple duration from scroll speed** when an animation should play once at a position, not be scrubbed: a scroll-driven trigger toggles a state (class or custom property), and a normal duration-based animation runs from that state.
- **Pinned stacks and horizontal pans** with a scroll-trigger library (`timeline-library.md`): start at `"top top"`, pin a wrapper, scrub the inner track, linear easing for horizontal travel.
- **Scroll reveals** for "appear as it enters" use the library's in-view helper or an IntersectionObserver with `once`, not a pinned timeline.
- **Never** drive animation from `window` scroll listeners or React state holding `scrollY`; both re-run every frame.
- Grain and noise overlays sit on a fixed, `pointer-events: none` pseudo-element, never on a scrolling container.
- Under reduced motion: no parallax, no scroll-jacking, no scrubbed video; sections render in their final, composed state.

## Depth layers

Assign each layer a depth before coding; the deeper the layer, the slower it moves and the softer it gets.

| Depth | Content | Parallax factor | Blur | Scale |
|---|---|---|---|---|
| 0 | far background | 0.10 | 8 px | 0.70 |
| 1 | glow, atmosphere | 0.25 | 4 px | 0.85 |
| 2 | mid decorations | 0.50 | 0 | 1.00 |
| 3 | main subject | 0.80 | 0 | 1.05 |
| 4 | text and UI | 1.00 | 0 | 1.00 |
| 5 | foreground effects | 1.20 | 0 | 1.10 |

Decorative layers get `aria-hidden="true"`; text always sits on layer 4 and never moves faster than the reader. On coarse pointers (`(pointer: coarse)`) reduce or drop the parallax.

## Asset audit before coding (read-only)

Inspect every supplied image before building and tell the user what you found:

- **Format:** JPEG never has transparency; a PNG may have a fake (opaque) background.
- **Background status:** clean cutout, solid light, solid dark, or a full scene.
- **Judge whether the background must go:** remove it only for elements meant to float (isolated products, figures, logos on depth 2 or 3); keep it for screenshots, full-bleed photographs, artworks, mockups and depth-0 backgrounds, where the background is the content.
- **Size and depth:** one hero asset (the largest, depth 3), companions at roughly 15 to 25 % of the hero's display size, small accents; state the depth assignment for each asset before building.
- Never remove or replace a background silently; get confirmation.

## Verification at six positions

A scroll page has no single state; failures live between the two positions you happened to look at. For every section, capture the page at six scroll positions spread across that section's scroll span (0, 20, 40, 60, 80 and 100 %), at a desktop and a phone viewport and once with reduced motion. The capture itself can be run by the `ui-design-reviewer` scroll audit or any headless browser; then check:

- **Dead scroll:** consecutive positions where nothing visible changes and no authored pause was intended.
- **Cues that never arrive:** text or controls that never reach full opacity or their final position inside their span.
- **Contrast on the composited frame:** measure text contrast against the actual pixels under each line at the brightest frame, not against the CSS background colour; fix with a local scrim behind the text, never a full-frame dark overlay.
- **Phone composition:** a separate mobile composition, not the desktop one shrunk; tap targets grown.
- **Reduced motion:** every section complete and readable without movement.
- **The ending resolves** instead of fading into a footer.
- Then scroll the page once cold and note one word per section for what it felt like; where that disagrees with the intended feeling, the page is wrong.

Headless browsers cannot reproduce a phone's video decoder, autoplay policy, low-power mode or touch scrolling: report scrubbed video and touch behaviour as "not verified on device" until checked on real hardware.

## Real-time (WebGL) heroes

P0 before shipping a canvas or shader hero:

- [ ] Shaders compile with error logging (`getShaderInfoLog`) so a typo fails loudly, not as a silent black canvas.
- [ ] No WebGL errors after the first frame (`getError()` clean).
- [ ] Device pixel ratio clamped to 2; the canvas resizes crisply (viewport updated on resize, no stretching).
- [ ] A graceful message, not a blank page, when the context is unavailable; `alpha: false` when no transparency is needed.
- [ ] The overlay text keeps readable contrast over the brightest frame; the visual never sits under the whole headline.
- [ ] Under `prefers-reduced-motion: reduce` the scene renders a single still frame (or a static image) instead of animating.
- [ ] The render loop pauses when the tab is hidden (`visibilitychange`) and when the canvas is off-screen.
- [ ] Performance measured at device pixel ratio 2 on a production build: full-screen passes (bloom, grain, depth of field) cost per pixel, not per object.
