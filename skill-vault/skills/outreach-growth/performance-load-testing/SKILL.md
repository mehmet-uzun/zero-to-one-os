---
name: performance-load-testing
description: "Writing, running or gating load, stress, spike or soak tests and micro-benchmarks with p95/p99 latency, throughput and error-rate thresholds. TR: yük testi, stres testi, benchmark, kapasite testi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Performance and load testing

Build load tests and benchmarks that are safe to run and statistically meaningful, with thresholds that act as a pass/fail gate. Tool-agnostic; examples use k6, an open-source load testing CLI (`brew install k6`, or the vendor's package repository on Linux).

## When to use
- Writing or running load, stress, spike or soak tests against an HTTP API, WebSocket or page.
- Setting p95/p99 latency, throughput and error-rate thresholds as a CI gate for performance regressions.
- Micro-benchmarking a function or comparing two implementations.

## When not to use
- Finding why a specific path is slow (profile it first with a diagnosis method), or applying and verifying an optimization.
- Functional correctness tests.

## Safety rules (apply first)
- Never apply load to production or to any target the user has not explicitly approved. Ask for the target and confirm it.
- If the target looks like a third-party service (external domain you do not own), warn and stop for confirmation.
- Default to a conservative profile: 50 virtual users, 60 s, 10 s ramp-up, unless told otherwise.
- Always ramp up gradually and include a warm-up phase before measuring. Record baseline metrics before the test.
- Abort the run when the error rate exceeds 10 percent (cascading failure risk).
- Credentials come from environment variables, never from the script. Use synthetic data, not real customer data.
- Optional and off by default: cloud result upload and time-series database output (paid or hosted).

## Test types
| Type | Purpose | Shape |
|---|---|---|
| Smoke | Verify the script works | 1-5 VUs, short |
| Load | Expected traffic | Target VUs from real traffic, ramp, hold, ramp down |
| Stress | Find breaking point | Ramp beyond capacity until errors rise |
| Spike | Sudden surge and recovery | Rapid up and down |
| Soak | Leaks and long-term stability | Moderate load, hours |

## Steps (load test)
1. Define target URL and method, expected concurrency, duration, payload, headers; start with a smoke run at 1-5 VUs.
2. Detect an installed tool (k6, wrk/wrk2, autocannon, hey, ab, Artillery); recommend k6 if none. Write one script per scenario.
3. Warm up (about 10 connections, 10 s), then run staged load: stage 1 expected load, stage 2 peak at 2x, stage 3 stress until the error rate approaches 5 percent.
4. Set thresholds as the gate, for example:
   ```javascript
   import http from 'k6/http';
   import { check, sleep } from 'k6';
   export const options = {
     stages: [
       { duration: '10s', target: 10 },   // warm-up
       { duration: '30s', target: 50 },   // expected
       { duration: '60s', target: 50 },
       { duration: '10s', target: 0 },
     ],
     thresholds: {
       http_req_duration: ['p(95)<500', 'p(99)<1000'],
       http_req_failed: ['rate<0.01'],
       http_reqs: ['rate>100'],
     },
   };
   export default function () {
     const res = http.get(`${__ENV.BASE_URL}/users`, { headers: { Authorization: `Bearer ${__ENV.API_TOKEN}` } });
     check(res, { 'status is 200': (r) => r.status === 200 });
     sleep(1);
   }
   ```
   Run: `BASE_URL=https://staging.example.test API_TOKEN=... k6 run --out json=results.json load.js`. A failed threshold gives a non-zero exit code, which fails the CI job. Use abort-on-fail threshold options for the 10 percent error stop.
5. Parameterize data with a shared array (large CSV or JSON loaded once), tag requests (`tags: { endpoint: 'users' }`) for per-endpoint analysis, chain requests to extract tokens, add custom Trend/Rate/Counter metrics when built-ins do not fit.
6. Collect per stage: requests per second, latency P50/P95/P99 (percentiles, never only averages), error rate and types, CPU and memory if reachable.
7. Identify the breaking point and the bottleneck (for example connection pool exhaustion) and report:
   ```
   | Stage  | Concurrency | RPS  | P50 | P99  | Errors |
   | Normal | 10          | 500  | 20  | 85   | 0%     |
   | Peak   | 50          | 1200 | 45  | 200  | 0.1%   |
   | Stress | 200         | 800  | 500 | 2000 | 5.2%   |
   Breaking point: ~150 concurrent connections. Bottleneck: ...
   ```
   Save a timestamped report file next to the raw output.
8. In CI: run the smoke or short load on every merge, the long profile nightly; upload raw results as an artifact.

Interpretation guide: p95 under 300 ms good, 300-500 warning, over 500 bad (adjust to your SLA); error rate under 0.1 percent good, over 1 percent bad; a growing VU count or unexpected spike is a warning sign.

## Steps (micro-benchmark)
1. Pick the runtime's native tool: `go test -bench=. -benchmem`, `vitest bench`, `pytest-benchmark` or `timeit`, `criterion` for Rust.
2. Warm up first (JIT, caches); run at least 100 measured iterations; vary input size (small, medium, large), for example Go sub-benchmarks `b.Run(fmt.Sprintf("size=%d", n), ...)` with `b.ResetTimer()` after setup and a fresh copy of the input per iteration when the operation mutates it.
3. Measure ops/sec, mean time per op, P99, and memory allocation per op (`-benchmem`).
4. Report standard deviation next to the mean, the environment (hardware, runtime version, load), and a comparison table with relative difference and confidence:
   ```
   | Implementation | ops/sec | avg (ms) | P99 (ms) | mem (MB) |
   | Original  | 10,000 | 0.10 | 0.25 | 2.1 |
   | Optimized | 25,000 | 0.04 | 0.08 | 1.8 |
   ```
5. Run on consistent hardware, reduce GC pauses where the runtime allows, and repeat the run to see the noise floor.

## Verification
- Smoke run passes before scaling; thresholds fail deliberately on a known-slow target (negative control).
- Report includes stage table, percentiles, error rate, breaking point, environment and the exact command.
- Benchmarks state iteration count and standard deviation.

## Pitfalls
- Passing locally and failing in CI: environments differ in CPU and network; compare like with like.
- Inconsistent runs: external dependencies, random data, or polluted test data.
- Load generator itself saturated (CPU or memory) mistaken for server limits; use shared arrays and fewer VUs, or distribute.
- Thresholds too strict at first: start relaxed, tighten from history.
- Averages hide tail latency; always report percentiles.
