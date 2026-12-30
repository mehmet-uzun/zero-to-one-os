# Performance probe (optional mode)

A light lab measurement inside the QA sweep: real numbers from the browser, compared with a budget and, when one exists, with a previous run. For budget design, field data and optimization work use `web-performance-budget`; to find the cause of a known slowdown use `perf-investigator`.

## Rules

- Measure, do not estimate: read `performance` entries from the live page.
- Serialize inside the page (`JSON.stringify` in the evaluated expression): performance entries are getter objects and arrive empty across the bridge otherwise.
- A metric the page did not emit is `null` (N/A), never 0.
- Network timing jitters: run each page 3 times in a fresh session and keep the median of each metric when the numbers matter.
- Compare against this app's own baseline before judging absolute numbers; 2 s is fine for a dashboard and slow for a landing page.
- Flag third-party scripts as context; recommendations target first-party resources.
- Byte counts come from `transferSize`, which is 0 for cached resources and for cross-origin resources without `Timing-Allow-Origin`. Measure with a cold session and say when third-party bytes are invisible.

## Collect

Navigation, paint and resource summary (one page load per session):

```bash
playwright-cli -s=qa-perf open http://localhost:3000/
playwright-cli -s=qa-perf --raw eval "JSON.stringify((() => { const n = performance.getEntriesByType('navigation')[0]; const fcp = performance.getEntriesByType('paint').find(e => e.name === 'first-contentful-paint'); const r = performance.getEntriesByType('resource'); const bytes = f => r.filter(f).reduce((s, e) => s + (e.transferSize || 0), 0); return { ttfb_ms: n ? Math.round(n.responseStart - n.requestStart) : null, fcp_ms: fcp ? Math.round(fcp.startTime) : null, dom_interactive_ms: n ? Math.round(n.domInteractive) : null, full_load_ms: n && n.loadEventEnd ? Math.round(n.loadEventEnd) : null, total_requests: r.length + 1, total_transfer_bytes: bytes(() => true) + (n ? n.transferSize || 0 : 0), js_bytes: bytes(e => e.initiatorType === 'script'), css_bytes: bytes(e => /\.css(\?|$)/.test(e.name)) }; })())"
```

Largest Contentful Paint and Cumulative Layout Shift (buffered observers):

```bash
playwright-cli -s=qa-perf --raw eval "new Promise(res => { let lcp = null, cls = 0; new PerformanceObserver(l => { const e = l.getEntries().pop(); if (e) lcp = Math.round(e.startTime); }).observe({ type: 'largest-contentful-paint', buffered: true }); new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); setTimeout(() => res(JSON.stringify({ lcp_ms: lcp, cls: Math.round(cls * 1000) / 1000 })), 1500); })"
```

Interaction latency: INP needs real interactions. After the interaction probes on a page, read the longest buffered event duration as a lab approximation and label it "INP (lab approx.)". `null` means no interaction above the 104 ms buffering threshold happened (good) or no interaction at all; say which.

```bash
playwright-cli -s=qa-perf --raw eval "new Promise(res => { let m = null; new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.interactionId) m = Math.max(m || 0, Math.round(e.duration)); }).observe({ type: 'event', buffered: true }); setTimeout(() => res(JSON.stringify({ inp_ms: m })), 500); })"
```

Slowest resources and render-blocking resources (the `renderBlockingStatus` field is Chromium-only; N/A elsewhere):

```bash
playwright-cli -s=qa-perf --raw eval "JSON.stringify({ slowest: performance.getEntriesByType('resource').map(r => ({ name: r.name.split('/').pop().split('?')[0], type: r.initiatorType, bytes: r.transferSize, ms: Math.round(r.duration), thirdParty: new URL(r.name).origin !== location.origin })).sort((a, b) => b.ms - a.ms).slice(0, 10), renderBlocking: performance.getEntriesByType('resource').filter(r => r.renderBlockingStatus === 'blocking').map(r => r.name.split('/').pop()) })"
```

Save the merged numbers per page as `REPORT_DIR/perf.json`:

```json
{"pages": {"/": {"ttfb_ms": 120, "fcp_ms": 450, "lcp_ms": 800, "cls": 0.02, "inp_ms": null,
                 "dom_interactive_ms": 600, "full_load_ms": 1400, "total_requests": 42,
                 "total_transfer_bytes": 1250000, "js_bytes": 450000, "css_bytes": 85000}}}
```

## Compare and budget

```bash
python3 scripts/qa_tool.py perf-compare --current REPORT_DIR/perf.json \
  [--baseline <previous-run>/perf.json] [--budget budget.json]
```

Exit 1 when any metric is a REGRESSION or fails its budget. Without `--baseline` the comparison is reported as unavailable and only the budget is checked; recommend keeping this run's `perf.json` as the next baseline.

Regression thresholds (current versus baseline):

| Metric kind | REGRESSION | WARNING |
|---|---|---|
| Timing (`*_ms`) | over +50% or over +500 ms | over +20% |
| Bytes (`*_bytes`) | over +25% | over +10% |
| Request count | (none) | over +30% |
| CLS | delta only; judged by the budget | |

A zero baseline makes the percentage N/A; the absolute timing rule still applies. Negative deltas are improvements.

Default budgets (FAIL at or above the budget, WARNING from 90%):

| Metric | Budget | Source |
|---|---|---|
| TTFB | 800 ms | web.dev "good" |
| FCP | 1.8 s | web.dev "good" |
| LCP | 2.5 s | Core Web Vitals "good" |
| INP | 200 ms | Core Web Vitals "good" |
| CLS | 0.1 | Core Web Vitals "good" |
| HTTP requests | 50 | app-shell default |
| Total transfer | 2 MB | app-shell default |
| JavaScript | 500 KB | app-shell default |
| CSS | 100 KB | app-shell default |

For content and landing pages pass a stricter budget file, for example `{"total_transfer_bytes": 1000000, "js_bytes": 200000}`. The budget grade is A when every measured metric is under budget (PASS or WARNING), B at two thirds or more, C at half or more, D below half.

## Report

Add a performance section with, per page: the metrics table from `perf-compare`, the budget grade, the five slowest resources (third-party marked), render-blocking resources, and at most three first-party recommendations (code-split a large bundle, defer a blocking script, size images to prevent layout shift, lazy-load below-the-fold media). Each budget FAIL or REGRESSION becomes a Performance finding with its severity from the taxonomy (over 3 s visible delay is at least Medium).
