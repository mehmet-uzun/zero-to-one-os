# Operator dashboards

A dashboard exists to answer four questions fast, in this order:

1. **Is it healthy?** SLO attainment, error budget left, burn rate, availability.
2. **Where is the bottleneck?** Latency percentiles, saturation, the slowest route, queue or query.
3. **What changed?** Traffic and error mix over time, deploys and version per instance, config or flag changes.
4. **What should I do?** Firing alerts with runbook links; links to the deeper dashboards.

Start from these questions, not from the list of available metrics. A panel that answers none of them is removed.

## Methods to pick signals

- **Golden signals** for any user-facing service: latency, traffic, errors, saturation.
- **RED** for request-driven services: rate, errors, duration (per route).
- **USE** for resources (CPU, memory, disks, connection pools, queues): utilization, saturation, errors.

## Structure

1. Overview row (stats and gauges): SLO attainment, budget remaining, burn rate, current error ratio.
2. Performance row: latency p50/p95/p99 (one panel, three series), slowest routes table.
3. Resources row: saturation of the limiting resource for this service type.
4. Service-specific row (below).
5. Changes and actions: traffic by status, version per instance, deploy annotations, firing alerts table.

Defaults: time range 6 h for operations (1 d to 7 d for trends), refresh 1 m, variables for environment and instance, deploy annotations on every time series.

Service-specific panel sets:

| System | Panels |
|---|---|
| Search cluster | cluster health status, unassigned shards, search latency, indexing rate, heap and GC pauses |
| Message log / broker | broker count, under-replicated partitions, messages in/out, consumer lag per group, disk and network |
| API gateway / ingress | request rate, p50/p95/p99, error ratio, upstream health, active connections |
| Work queue | oldest message age, depth, publish vs consume rate, dead letters |
| Database | connections used vs max, replication lag, query p95, lock waits, slow queries |
| Batch job | success ratio, time since last success, duration p95, items processed |

## Generator

```bash
python3 scripts/dashboard_generator.py --service checkout --type api --slo-target 99.9 --format markdown   # review panel list
python3 scripts/dashboard_generator.py --service checkout --type api --slo-target 99.9 --format grafana --output checkout.json
```
Types: `api`, `web`, `worker`, `queue`, `database`. Every generated panel has a title, a unit, thresholds where meaningful, and its question as the description. Replace default metric names (`--requests-metric`, `--duration-metric`, or edit the output) with the ones the service actually exports.

## Quality checklist

- [ ] valid dashboard JSON, imported without errors
- [ ] every panel renders live data (no "no data" panels left in)
- [ ] sections grouped by question; at most about 7 to 9 panels visible per screen
- [ ] titles and units on every panel; thresholds and colors mean something (red = act)
- [ ] SLO target drawn as a reference line on the attainment and latency panels
- [ ] variables for the common filters; sensible default time range and refresh
- [ ] no vanity panels (totals that never change a decision)
- [ ] dashboard JSON committed and reviewed like code

Role-specific views (executive, developer) are separate dashboards built from the same recording rules; do not overload the on-call board.
