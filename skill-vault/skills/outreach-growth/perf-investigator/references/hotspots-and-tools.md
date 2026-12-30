# Hotspots, profilers and thresholds

Hypothesis sources when profile data is thin, the profilers worth reaching for per language, and reference thresholds for web performance. Everything here is a suggestion: a static finding is a hypothesis until a measurement confirms it.

## Contents

- Static anti-pattern scan
- Algorithmic patterns
- Database and network checks
- Impact rule
- Profilers by language
- Web performance thresholds

## Static anti-pattern scan

Use when no profiler can run, or to form the next hypothesis. Label every finding "unmeasured" until a benchmark or profile backs it.

| Area | Look for | Typical cost |
|---|---|---|
| Data access | N+1: a query inside a loop over rows; ORM lazy loading in a loop | one round trip per row |
| Data access | Unbounded queries: no LIMIT, no pagination, `find()` over a whole table | grows with table size |
| Data access | WHERE or JOIN columns without an index on large tables; no connection pooling | full scans, connection setup per request |
| Async and concurrency | Synchronous blocking I/O on a request or event-loop path (for example reading files synchronously in a handler) | blocks every other request |
| Async and concurrency | Sequential awaits of independent calls that could run together | sum of latencies instead of the maximum |
| Async and concurrency | CPU-heavy work on an event loop or a request thread; busy-wait or tight polling | latency spikes for everyone |
| Resources | Listeners, timers, streams, handles or connections opened without a release path | memory and handle growth |
| Resources | Large allocations or string concatenation inside hot loops | GC pressure, quadratic copying |
| Network and I/O | External calls without a timeout; retries without backoff | hangs, retry storms |
| Network and I/O | Chatty protocols: many small calls where one batch would do; uncompressed large responses | round trips, bandwidth |
| Caching | Repeated expensive computation with the same inputs and no memoization | repeated CPU |

## Algorithmic patterns

| Pattern | Complexity | Better alternative |
|---|---|---|
| Nested loops over the same data to find matches | O(n^2) | Index once in a map or set, then O(1) lookups |
| Repeated linear searches in a loop | O(n) per search | Build a map keyed by the search field |
| Sorting inside a loop | O(n^2 log n) | Sort once outside the loop |
| String concatenation in a loop | O(n^2) copying | Collect parts and join once |
| Deep-cloning large objects on every call | O(n) per call | Share immutable data or copy shallowly |
| Recursion over overlapping subproblems without memoization | exponential | Memoize or iterate bottom-up |

Reduce complexity before micro-optimizing: a better algorithm beats a faster constant.

## Database and network checks

- Run the slow query with the engine's plan output (`EXPLAIN ANALYZE` in PostgreSQL, `EXPLAIN ANALYZE` or `EXPLAIN FORMAT=JSON` in MySQL) on a copy or a read replica; never on a production primary without approval.
- Detect N+1 by correlating application request logs with the database query log: query count per request is the number to report.
- Check pool metrics: active connections, wait time for a connection, pool size versus concurrency.
- For network latency, time each hop separately (DNS, connect, TLS, time to first byte, transfer) and report p50, p95 and p99, not the average.

## Impact rule

Estimate impact as cost per call multiplied by call frequency at the system's real scale. Do not flag gains that cannot matter: saving 1 ms on a path called once an hour is noise. What matters for 100 users differs from what matters for 100,000; say which scale you assumed.

## Profilers by language

All optional; use what the project already has before adding anything.

| Language | CPU | Memory | Notes |
|---|---|---|---|
| JavaScript / Node.js | `node --cpu-prof`, `node --prof` with `--prof-process`, DevTools Performance | `node --inspect` + DevTools heap snapshots, `--heap-prof` | Flame graphs: look at the widest frames |
| Python | `cProfile` + `pstats`, `py-spy` (sampling, attaches to a running process) | `tracemalloc`, `memray` | `py-spy dump` shows where a stuck process is |
| Go | `pprof` CPU profile, `go test -bench` with `benchstat` | `pprof` heap (`inuse_space`, `alloc_space`) | `go tool trace` for scheduler and blocking |
| Java / JVM | async-profiler, Java Flight Recorder | heap dump via `jcmd`, JFR allocation events | `jstack` or `jcmd Thread.print` for stuck threads |
| Rust | `perf` + flamegraph, `samply` | `heaptrack`, `dhat` | `criterion` for micro-benchmarks |
| Databases | plan output, slow-query log | buffer and cache hit ratios | Measure on representative data volumes |

Heavy load, stress and soak tests are a separate job (performance-load-testing): use them when the question is capacity, not "why is this slow".

## Web performance thresholds

Reference "good" thresholds for user-facing pages, measured at the 75th percentile of real page loads, or in a lab run when field data is missing:

| Metric | Good | Typical action when exceeded |
|---|---|---|
| Largest Contentful Paint (LCP) | < 2.5 s | Faster server response, preload the hero resource, lazy-load below the fold |
| Interaction to Next Paint (INP) | < 200 ms | Break up long tasks, move work off the main thread |
| Cumulative Layout Shift (CLS) | < 0.1 | Reserve space for images, ads and late content |
| First Contentful Paint (FCP) | < 1.8 s | Inline critical CSS, defer non-critical scripts |
| Total Blocking Time (TBT, lab) | < 200 ms | Code splitting, smaller JavaScript |
| JavaScript bundle (gzipped, initial route) | < 200 KB as a starting budget | Tree shaking, route-level splitting, lighter dependencies |

Optional tooling, downloaded on first use with `npx` and run only against local or approved URLs: `npx lighthouse <url> --only-categories=performance`, `npx source-map-explorer <bundle.js>`, `npx webpack-bundle-analyzer <stats.json>`. Prefer tools already in the project's dev dependencies.
