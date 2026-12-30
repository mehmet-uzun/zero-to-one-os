# Budgets and thresholds

## Core Web Vitals (field, 75th percentile of page loads)

| Metric | Measures | Good | Needs improvement | Poor |
|---|---|---|---|---|
| LCP | loading: largest element in the viewport rendered | <= 2.5 s | 2.5 to 4 s | > 4 s |
| INP | responsiveness: slowest interaction of the visit (one outlier ignored per 50 interactions) | <= 200 ms | 200 to 500 ms | > 500 ms |
| CLS | visual stability: largest burst of unexpected layout shifts | <= 0.1 | 0.1 to 0.25 | > 0.25 |

A page passes when 75 percent of real visits are "good" for each metric, on mobile and desktop separately. FID is retired; do not report it.

## Supporting metrics

| Metric | Good | Where |
|---|---|---|
| TTFB | <= 0.8 s (poor > 1.8 s) | field and lab |
| FCP | <= 1.8 s | field and lab |
| TBT | <= 200 ms | lab only (proxy for INP) |
| Speed Index | <= 3.4 s on mobile | lab only |
| Lighthouse performance score | 90-100 green, 50-89 orange, 0-49 red | lab only |

## Resource budget (per page, compressed transfer unless noted)

| Resource | Budget | Why |
|---|---|---|
| Total page weight | < 1.5 MB | loads in about 4 s on a slow mobile connection |
| JavaScript | < 300 KB | parse and execute time dominates on mid-range phones |
| CSS | < 100 KB | render-blocking |
| Above-the-fold images | < 500 KB | LCP |
| Fonts | < 100 KB | text render, layout shift |
| Third-party (all) | < 200 KB | latency and main-thread time you do not control |
| Critical inline CSS | < 14 KB | fits the first round trip |

## Bundle thresholds (gzip)

| Item | Warning | Error |
|---|---|---|
| First-load JS for a route | 200 KB | 300 KB |
| Any single chunk | 150 KB | 250 KB (team ceiling often 200 KB) |
| Total JS shipped by the build | 1 MB | 2 MB |

`scripts/bundle_budget.py` checks build-directory totals and the largest chunk; per-route first-load JS comes from the framework's build summary (route size table) or a network trace of that route.

## Weight and friction evidence

Record these alongside the metrics; they explain a slow or tiring page even when scores look acceptable:

- Initial JS bytes for the primary view (compressed and uncompressed).
- Network request count for the primary view (and how many are third-party).
- Number of animations running on an idle screen.
- Number of modals, banners, badges or prompts shown on first load.
- Long tasks over 50 ms during load (count and longest).

## Regression rules

- Compare medians of at least 3 runs under the same tool version, URL, device profile and network throttling.
- A performance score drop of more than 5 points against the previous baseline is a regression.
- Metric warnings: LCP, FCP or Speed Index worse by more than 10 percent and 100 ms; TBT by more than 10 percent and 50 ms; CLS by more than 0.02.
- Bundle: a category growing by more than 5 percent and 10 KB gzip is a regression.
- Field data moves slowly (28-day windows); confirm lab regressions there over the following weeks.
