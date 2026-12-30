# Tracing a CLI session

A trace records every action with DOM snapshots before and after it, screenshots, network activity, console messages and timing.

## Record

```bash
playwright-cli tracing-start
playwright-cli open https://example.com
playwright-cli click e1
playwright-cli fill e2 "test"
playwright-cli tracing-stop
```

Start tracing before the problem, so the trace covers the whole flow that leads to it, not only the failing step.

## Output

`tracing-start` writes into `.playwright-cli/traces/`:

| File | Content |
|---|---|
| `trace-{timestamp}.trace` | Action log: every click, fill and navigation, DOM snapshots before and after each action, screenshots, timing, console messages, source locations |
| `trace-{timestamp}.network` | Requests and responses with headers, bodies, timing (DNS, connect, TLS, TTFB, download), sizes, failures |
| `resources/` | Cached images, fonts, stylesheets, scripts and response bodies needed to rebuild page state |

## What a trace captures

| Category | Details |
|---|---|
| Actions | Clicks, fills, hovers, keyboard input, navigations |
| DOM | Full snapshot before and after each action |
| Screenshots | Visual state at each step |
| Network | Requests, responses, headers, bodies, timing |
| Console | `console.log`, `warn`, `error` |
| Timing | Duration of each operation |

## Uses

- **Failed action:** trace the flow, then look at the DOM state at the moment the click was attempted.
- **Slow page:** trace the load and read the network waterfall for slow resources.
- **Evidence:** record a complete flow so the exact sequence of events can be shown later. Use test data only; a trace stores every value typed into the page.

## Trace, video or screenshot

| | Trace | Video | Screenshot |
|---|---|---|---|
| Format | trace files | `.webm` | `.png` / `.jpeg` |
| DOM inspection | yes | no | no |
| Network details | yes | no | no |
| Step-by-step replay | yes | continuous | single frame |
| Size | medium | large | small |
| Best for | debugging | demos | quick capture |

## Housekeeping

```bash
find .playwright-cli/traces -mtime +7 -delete   # traces older than 7 days
```

Tracing adds overhead, large traces take disk space, and some dynamic content does not replay perfectly.

Traces produced by Playwright Test runs (`trace.zip` under `test-results/`) are inspected with the trace CLI: [trace-inspection.md](trace-inspection.md).
