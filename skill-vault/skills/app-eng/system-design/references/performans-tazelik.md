# Performance and freshness

For latency-sensitive paths: realtime dashboards, data feeds, streaming agents, gateways, queues, caches. Engineering method only; it does not authorize live trading or other consequential production actions.

## Split the metrics

Never collapse everything into "fast". Track separately:

- p50, p95 and p99 latency
- throughput
- freshness age (now minus the source timestamp of the data shown)
- queue depth
- cache hit rate
- provider or upstream API response time
- client render time
- correctness under load
- failure and retry behavior

## Map the hot path and measure each segment

Write the path from event to visible state, then time every segment on its own:

```text
source event -> provider API -> ingest worker -> queue -> cache -> edge route
-> client stream -> client render -> user-visible state
```

## Optimization order

1. Remove unnecessary round trips.
2. Cache stable reads with freshness metadata attached.
3. Batch small calls and writes.
4. Move compute closer to the data or the user.
5. Split hot and cold paths.
6. Apply backpressure before queues grow unbounded.
7. Use streaming only when it improves freshness or user experience.
8. Add canaries for stale data, degraded providers and bad cache state.

## Verify with live readbacks

When a deployed surface exists, check the delivered result, not the source: HTTP timing and response headers, upstream freshness timestamp, queue or job state, edge and cache state, real client verification of freshness, logs around retries and degraded mode.

## Guardrails

- Do not drop required validation to gain speed.
- A fast cache hit must not hide stale data: serve the freshness age with the value and define a maximum acceptable age.
- Do not claim millisecond behavior from client labels; measure.
- No destructive migrations or customer-impacting deploys without an explicit approval gate.
- Keep secrets and private payloads out of logs and benchmark artifacts.
- Do not invent benchmark numbers; say "depends on workload, measure it".
