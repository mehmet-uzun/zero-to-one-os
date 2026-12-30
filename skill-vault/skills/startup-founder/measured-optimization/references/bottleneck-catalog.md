# Common bottlenecks and how to prove them

Use as hypotheses to test, never as automatic prescriptions. Each row needs evidence from the measurement (a count, a plan, a profile phase) before a fix is written.

| Pattern | Evidence to collect | Typical fix | Verify |
|---|---|---|---|
| N+1 queries | Query count per request grows with result size (query log, ORM debug) | One joined or batched query (`IN` list, eager load, DataLoader-style batching) | Query count constant; same rows returned |
| Missing index | `EXPLAIN ANALYZE` shows sequential scan on a filtered or joined column | Index on the filter/join columns; check write cost | Plan shows index scan; timing before/after |
| `SELECT *` and no pagination | Payload and row counts are far above what the consumer uses | Select needed columns; limit and page | Response bytes and time before/after |
| Sequential awaits on independent work | Trace shows phases summed instead of overlapped | Run independent calls concurrently (`Promise.all`, `asyncio.gather`, goroutine group), bounded | Total time near the longest phase; ordering and error semantics unchanged |
| Oversized responses | Payload size, serialization time | Trim fields, compress, paginate | Bytes before/after; consumers still satisfied |
| Missing caching | Same expensive result computed repeatedly | Memoize pure functions, request-scoped cache, HTTP cache headers (ETag, Cache-Control) | Hit rate; explicit invalidation; bounded size |
| Quadratic algorithm | Time grows super-linearly with input size in a size sweep | Hash lookup (map/set), sort plus binary search, single-pass partition, stream instead of load-all | Size sweep is now near linear |
| Wrong data structure | Repeated shifting, scanning or rebuilding in the profile | Set/map for membership, typed arrays for numeric data, deque for queues | Whole consumer path measured, not the container alone |
| Unnecessary UI re-renders | Profiler shows components re-rendering with unchanged props | Stabilize identities, narrow subscriptions, memoize, virtualize long lists | Render count before/after; update ordering preserved |
| Whole-library import | Bundle analyzer shows a large dependency for one function | Import the specific function, dynamic import for heavy parts, lighter alternative | Bundle size and load time |
| Unoptimized images and assets | Network waterfall, asset sizes | Correct sizing, modern formats, lazy loading, defer non-critical scripts | Transferred bytes, load metrics |
| Leak or unbounded retention | Memory grows across repeated identical operations; heap snapshot retainers | Release listeners, bound caches, stream large inputs | Retainer evidence first; flat memory over N cycles |
| Duplicate parsing, copying, validation | Phase timings show repeated transforms of the same data | Remove only after identifying the ownership and trust boundary; never weaken parsing of external input | Behavior tests; same validation at the boundary |
| Work in the wrong layer or too eagerly | Cost paid by paths that do not need it (idle, hidden, collapsed) | Defer to first use; measure first-use cost and retained state too | Deferral is not deletion: first activation measured |
| Unbounded connections or missing pooling | Connection setup dominates the profile | Pool and reuse connections; add timeouts and circuit breaking for remote calls | Setup count; error behavior under failure |

## Profiling starters

- Browser: Performance panel, look for long tasks; Lighthouse for page-level budgets.
- Node: `node --cpu-prof` or `node --prof` then process the log; `autocannon` for HTTP load.
- Python: `cProfile`, `py-spy`.
- Go: `pprof`. JVM: Flight Recorder.
- Database: `EXPLAIN (ANALYZE, BUFFERS)`, slow query log.
- Anything: `/usr/bin/time -l` (macOS) or `/usr/bin/time -v` (Linux) for wall, CPU and max RSS.

## Example budgets (starting points, calibrate to your product)

Page load under 2 s, API response under 200 ms, database query under 50 ms, bundle under 200 KB for the main chunk, time to interactive under 3 s.

## When not to optimize

- It is already fast enough for the stated goal.
- The gain is a few milliseconds on an operation that takes seconds elsewhere.
- Readability would suffer for a small gain; remember the 2x rule for added complexity.
- The code is not on the hot path of the measured operation.
- The environment differs from production in a way that changes the answer (profile in a production-like setup).
