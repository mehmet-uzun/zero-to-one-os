# Diagnose LCP, INP and CLS

Find the element or interaction first, then the phase that dominates, then the fix. Snippets run in the browser console or ship temporarily behind a debug flag; remove them afterwards.

## Contents

1. LCP: element and sub-parts
2. INP: interaction and three phases
3. CLS: shifted elements and sources
4. Attribution with the web-vitals library
5. Metric to code-fix routing

## 1. LCP

Candidates: `<img>`, `<image>` inside SVG, video poster, CSS background image, block of text.

```js
new PerformanceObserver((list) => {
  const e = list.getEntries().at(-1);
  console.log('LCP', Math.round(e.startTime), 'ms', e.element, e.url || '(text)', { size: e.size });
}).observe({ type: 'largest-contentful-paint', buffered: true });
```

LCP = TTFB + resource load delay + resource load duration + element render delay.

| Dominant sub-part | Typical cause | Fix |
|---|---|---|
| TTFB (> 0.8 s) | slow backend, no edge cache, cold starts, redirects | cache HTML at the edge, stale-while-revalidate, fix slow queries, remove redirect chains, static or streamed rendering |
| Resource load delay | LCP image discovered late (CSS background, JS-inserted, lazy-loaded) | put it in the initial HTML as `<img>`, `fetchpriority="high"`, preload when it must stay in CSS, never `loading="lazy"` on it |
| Resource load duration | heavy image, wrong size | AVIF/WebP, `srcset` + `sizes`, compress, CDN |
| Element render delay | render-blocking CSS/JS, client-side rendering, font blocking text | inline critical CSS, defer scripts, render content on the server, `font-display` |

Typical gains: missing preload 0.5 to 1 s, oversized image 0.3 to 0.8 s, render-blocking CSS 0.2 to 0.5 s, client-rendered content 0.5 to 2 s.

## 2. INP

INP = input delay + processing time + presentation delay. Rules of thumb for a 200 ms budget: input delay < 50 ms, processing < 100 ms, presentation < 50 ms.

```js
new PerformanceObserver((list) => {
  for (const e of list.getEntries()) {
    if (!e.interactionId || e.duration < 100) continue;
    const inputDelay = e.processingStart - e.startTime;
    const processing = e.processingEnd - e.processingStart;
    const presentation = e.startTime + e.duration - e.processingEnd;
    console.log(e.name, e.target, Math.round(e.duration), 'ms',
      { inputDelay: Math.round(inputDelay), processing: Math.round(processing), presentation: Math.round(presentation) });
  }
}).observe({ type: 'event', buffered: true, durationThreshold: 16 });
```

| Dominant phase | Typical cause | Fix |
|---|---|---|
| Input delay | long tasks already running (hydration, third-party scripts, timers) | split long tasks, defer third-party, lazy-hydrate non-critical islands |
| Processing | heavy event handler, synchronous state update of a large tree | show feedback first, then yield (`await scheduler.yield()` where supported, else `setTimeout(0)`); move work to a worker; transitions or deferred values for non-urgent UI |
| Presentation | large DOM, expensive layout or paint after the update | smaller DOM, `content-visibility`, virtualization, avoid layout thrash, animate transform/opacity |

```js
// Yield inside long work so input can be handled
async function processAll(items) {
  for (let i = 0; i < items.length; i += 100) {
    items.slice(i, i + 100).forEach(expensiveOperation);
    await (globalThis.scheduler?.yield?.() ?? new Promise(r => setTimeout(r, 0)));
  }
}
```

Lab proxy: TBT and the Performance panel's long tasks; for real interactions record a trace while clicking the slow control.

## 3. CLS

```js
new PerformanceObserver((list) => {
  for (const e of list.getEntries()) {
    if (e.hadRecentInput) continue;
    console.log('shift', e.value.toFixed(4), e.sources?.map(s => s.node));
  }
}).observe({ type: 'layout-shift', buffered: true });
```

| Source | Fix |
|---|---|
| Images and video without dimensions | `width`/`height` attributes or CSS `aspect-ratio` |
| Ads, embeds, iframes | reserve space with `min-height` or an aspect-ratio container |
| Content injected above existing content (banners, consent bars) | reserve space, insert below the viewport, or overlay with transform |
| Web fonts swapping | `font-display: optional`, or match fallback metrics (below) |
| Animating layout properties | animate transform and opacity |
| Suspense/skeleton smaller than final content | size placeholders like the final content |

Fallback font metric matching removes the swap shift:

```css
@font-face {
  font-family: "Body Fallback";
  src: local("Arial");
  size-adjust: 105%;          /* tune per font pair */
  ascent-override: 95%;
  descent-override: 22%;
  line-gap-override: 0%;
}
body { font-family: "Body", "Body Fallback", sans-serif; }
```

Frameworks that generate fallback metrics automatically (for example the font helpers of SSR meta-frameworks) already do this; check before hand-tuning.

## 4. Attribution with the web-vitals library

For field data, the attribution build reports the element and the phases directly. Pin the version you install (for example `web-vitals@5`) and check its field names in its documentation:

```js
import { onLCP, onINP, onCLS } from 'web-vitals/attribution';
onLCP(({ value, attribution }) => send('LCP', value, attribution.target,
  { ttfb: attribution.timeToFirstByte, loadDelay: attribution.resourceLoadDelay,
    loadDuration: attribution.resourceLoadDuration, renderDelay: attribution.elementRenderDelay }));
onINP(({ value, attribution }) => send('INP', value, attribution.interactionTarget,
  { input: attribution.inputDelay, processing: attribution.processingDuration, presentation: attribution.presentationDelay }));
onCLS(({ value, attribution }) => send('CLS', value, attribution.largestShiftTarget));
```

Send with `navigator.sendBeacon` to your own endpoint; aggregate at the 75th percentile per page template and device class.

## 5. Metric to code-fix routing

Code-level fixes are written with `frontend-implementation`; start from its `references/rules-by-impact.md`:

| Metric | Rule families there |
|---|---|
| LCP | `async-*` waterfalls, `bundle-*`, `server-*` streaming and serialization, `rendering-resource-hints` |
| INP | `rerender-*`, `rendering-*`, `js-*`, `bundle-defer-third-party` |
| CLS | Suspense fallback sizing, `rendering-hydration-no-flicker`, image dimensions |
| TBT | `bundle-*`, `js-*`, third-party deferral |
