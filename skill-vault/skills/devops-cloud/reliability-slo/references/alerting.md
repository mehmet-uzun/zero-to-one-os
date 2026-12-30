# Alerting without fatigue

## Principles

- Page on symptoms users feel (error ratio, latency, freshness, burn rate), not on causes (CPU, memory, load). Causes go to dashboards and tickets.
- Every alert is actionable: it has an owner, a severity that matches its urgency, and a runbook link with the first three things to check.
- Two severities are enough for most teams: page (wake someone, user impact now or within hours) and ticket (fix during working hours). Info-level notifications are not alerts.
- Precision over recall for pages: few false positives, because ignored pages train people to ignore real ones.
- Hysteresis: a `for:` duration (typically 5 m) or multi-window logic so one bad scrape does not fire; resolve conditions that do not flap.
- Group related alerts into one notification and inhibit dependent alerts during a known upstream outage.
- Alert rules, recording rules and dashboards live in version control and go through review like code.

## Starting thresholds by component

Use SLO burn-rate alerts where an SLO exists; otherwise start here and tune from data.

| Component | Signal | Starting rule |
|---|---|---|
| Web / API | error ratio | > 1% for 5 m (page if user-facing) |
| Web / API | latency | p99 > 2 s for 10 m, or above the SLO threshold |
| Database | connections | > 90% of max for 5 m |
| Database | replication lag | above what readers tolerate (e.g. > 30 s) for 5 m |
| Queue | backlog | oldest message age above processing SLO; consumer lag growing for 15 m |
| Queue | dead letters | any increase (ticket) |
| Background job | failures | failure ratio > 5% over 1 h, or no successful run for 2x its interval |
| Host / volume | disk | predicted full within 4 h: `predict_linear(node_filesystem_avail_bytes[6h], 4*3600) < 0` |
| TLS | certificate | expires in < 14 days (ticket), < 3 days (page) |

## Rule hygiene

```yaml
groups:
  - name: checkout-alerts
    rules:
      - alert: CheckoutHighErrorRatio
        expr: job:http_requests_error:ratio_rate5m{job="checkout"} > 0.01
        for: 5m
        labels:
          severity: page
          service: checkout
        annotations:
          summary: "checkout error ratio {{ $value | humanizePercentage }} over 5m"
          runbook_url: "<runbook link>"
```
- Build alerts on recording rules named `level:metric:operations` (e.g. `job:http_requests_error:ratio_rate5m`); expensive expressions are computed once and dashboards reuse them.
- Validate before merge: `promtool check rules <file>`; add rule unit tests (`promtool test rules <test-file>`) for the alerts that page.
- Percentiles from histograms (`histogram_quantile`), never averages, for latency.

## Reducing noise with the optimizer

1. Export the current rules (JSON, or YAML when PyYAML is available) and, if you have it, per-alert history (fires per day, false-positive rate, share of firings that led to action).
2. Report only and review it with the on-call team:
   ```bash
   python3 scripts/alert_optimizer.py --input rules.json --history history.json
   ```
   It flags missing `for`, missing severity, missing runbook links, cause-based pages, duplicates, noisy or non-actionable alerts, services without an error or latency alert, too many paging alerts, and missing SLO burn-rate alerts.
3. Make the decisions (delete, demote to ticket, re-threshold from data, replace with burn-rate alerts). Then, if useful, write the conservative mechanical fixes:
   ```bash
   python3 scripts/alert_optimizer.py --input rules.json --output rules.optimized.json
   ```
   It only adds `for: 5m`, removes exact duplicates and annotates findings; it never changes thresholds or severities.
4. Verification loop: measure for one full on-call rotation: pages per shift, share of pages that led to action, alerts without a runbook. If the actionable share did not improve, re-run the report on the live rules and iterate.

## Cost of observability

- Sampling: keep 100% of errors and slow requests, sample the rest for traces; sample high-volume debug logs.
- Retention tiers: raw metrics for days to weeks, downsampled for months; logs hot for days, archived cheaper after.
- Cardinality: never put user IDs, request IDs or unbounded values in metric labels; watch series count per metric.
