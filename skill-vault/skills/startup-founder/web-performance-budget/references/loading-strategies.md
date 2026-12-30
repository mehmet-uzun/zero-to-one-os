# Loading strategies

## Contents

1. Server and transport
2. Critical rendering path
3. JavaScript
4. Images
5. Fonts
6. Third-party scripts and the facade pattern
7. Caching headers
8. Runtime hygiene

## 1. Server and transport

- TTFB under 0.8 s: cache HTML at the edge where possible, `stale-while-revalidate` for semi-dynamic pages, static or streamed rendering.
- Brotli (preferred) or gzip for text assets; HTTP/2 or HTTP/3.
- No redirect chains on the landing URL.

## 2. Critical rendering path

```html
<head>
  <link rel="preconnect" href="https://cdn.example.com" crossorigin>
  <link rel="preload" href="/hero.avif" as="image" fetchpriority="high">
  <link rel="preload" href="/fonts/body.woff2" as="font" type="font/woff2" crossorigin>
  <style>/* critical above-the-fold CSS, < 14 KB */</style>
  <link rel="preload" href="/styles.css" as="style" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link rel="stylesheet" href="/styles.css"></noscript>
  <script defer src="/app.js"></script>
</head>
```

- Preconnect only to origins used early (two or three at most); `dns-prefetch` for later ones.
- Preload only what the parser discovers late and the page needs immediately; every preload competes for bandwidth.
- No `@import` in CSS; no parser-blocking scripts in `<head>`.

## 3. JavaScript

- `defer` for app scripts, `async` for independent scripts, `type="module"` is deferred by default.
- Route-based code splitting by default; component-level for heavy widgets (editors, charts, maps); feature-flag or role-based loading for rarely used features.
- Import only what you use (`lodash/debounce`, not `lodash`); replace heavy libraries with smaller ones or platform APIs (`Intl` instead of date-formatting libraries where enough); check package size before adding a dependency.
- Remove unused dependencies and dead code; mark packages side-effect free only when true.
- Modern build targets; no blanket legacy polyfills.

## 4. Images

| Format | Use |
|---|---|
| AVIF | photos, best compression |
| WebP | photos, broad support |
| PNG | graphics needing lossless transparency |
| SVG | icons, logos, illustrations (optimize, reduce precision) |

```html
<picture>
  <source type="image/avif" srcset="hero-480.avif 480w, hero-960.avif 960w, hero-1440.avif 1440w" sizes="(max-width: 600px) 100vw, 50vw">
  <source type="image/webp" srcset="hero-480.webp 480w, hero-960.webp 960w, hero-1440.webp 1440w" sizes="(max-width: 600px) 100vw, 50vw">
  <img src="hero-960.jpg" width="1440" height="720" alt="..." fetchpriority="high">
</picture>
<img src="product.webp" width="400" height="300" alt="..." loading="lazy" decoding="async">
```

- The LCP image: eager, `fetchpriority="high"`, in the initial HTML, correctly sized via `srcset`/`sizes`. Every other image below the fold: `loading="lazy"`.
- Always `width` and `height` (or `aspect-ratio`) to reserve space.
- Generate variants at build time (image CDN, framework image component, or a build script with an image library); typical quality 70 (AVIF) to 80 (WebP, JPEG).

## 5. Fonts

```css
@font-face {
  font-family: "Body";
  src: url("/fonts/body-var.woff2") format("woff2");
  font-weight: 100 900;          /* one variable file instead of several weights */
  font-display: swap;            /* optional for non-critical faces */
  unicode-range: U+0000-00FF, U+0131, U+0152-0153;   /* subset to the scripts you need */
}
```

- WOFF2 only, subset to the languages served, variable fonts when several weights are used, self-host instead of a third-party font CSS request where possible.
- Preload the one or two faces used above the fold.
- Avoid layout shift on swap with fallback metric overrides (see [diagnose-lcp-inp-cls.md](diagnose-lcp-inp-cls.md)) or `font-display: optional`.

## 6. Third-party scripts and the facade pattern

- Inventory every third-party origin with its size, main-thread time and owner; remove what nobody owns.
- Load analytics with `async` or after the `load` event; tag managers count against the third-party budget.
- Load widgets on interaction or visibility:

```js
const io = new IntersectionObserver((entries) => {
  if (!entries[0].isIntersecting) return;
  const s = document.createElement('script');
  s.src = 'https://widget.example.com/embed.js';
  s.async = true;
  document.body.appendChild(s);
  io.disconnect();
});
io.observe(document.querySelector('#widget-slot'));
```

- **Facade**: render a lightweight static placeholder (thumbnail and play button for a video embed, a chat button for a chat widget) and load the real embed only when the user clicks it. Reserve the final size to avoid layout shift.

## 7. Caching headers

```
HTML                          Cache-Control: no-cache            (revalidate every time; or short s-maxage at the edge)
Hashed static assets          Cache-Control: public, max-age=31536000, immutable
Unhashed static assets        Cache-Control: public, max-age=86400, stale-while-revalidate=604800
Personal API responses        Cache-Control: private, no-store   (or private, max-age=0, must-revalidate)
```

Version assets by content hash so long caching is safe. Service workers: precache hashed assets, network-first for HTML, never cache personal responses in shared caches.

## 8. Runtime hygiene

- Batch DOM reads before writes (no layout thrashing); `requestAnimationFrame` for visual updates; debounce or throttle scroll and resize handlers, passive listeners for touch and wheel.
- Long lists: virtualization or `content-visibility: auto` with `contain-intrinsic-size`.
- Web workers for CPU-heavy work (parsing, image processing, search indexing).
- Pause animations and polling when the tab is hidden; no infinite animations on idle screens.
