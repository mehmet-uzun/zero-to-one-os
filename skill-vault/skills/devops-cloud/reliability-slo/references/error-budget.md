# Error budget, burn-rate alerts and policy

## Math

```
budget fraction = 1 - target/100
budget minutes  = budget fraction x window days x 24 x 60      (full-outage equivalent)
budget events   = budget fraction x valid events in the window
burn rate       = observed error ratio / budget fraction        (1 = budget ends exactly at window end)
```

| Target | 7 days | 28 days | 30 days | 90 days |
|---|---|---|---|---|
| 99% | 100.8 min | 403.2 min | 432 min | 1296 min |
| 99.5% | 50.4 | 201.6 | 216 | 648 |
| 99.9% | 10.08 | 40.32 | 43.2 | 129.6 |
| 99.95% | 5.04 | 20.16 | 21.6 | 64.8 |
| 99.99% | 1.008 | 4.032 | 4.32 | 12.96 |
| 99.999% | 0.1008 | 0.4032 | 0.432 (26 s) | 1.296 |

`python3 scripts/error_budget_calculator.py --target <T> --window-days <D>` computes all of this.

## Multi-window, multi-burn-rate alerts

Single-window alerts fail both ways: a 5-minute window pages on every blip, a long window notices only after the budget is gone. Each alert therefore checks a long window (filters blips) and a short window (the alert stops soon after recovery); it fires only when both exceed the threshold.

| Alert | Budget consumed | Long | Short | Burn rate (30 d window) | Burn rate (28 d window) | Severity |
|---|---|---|---|---|---|---|
| fast burn | 2% | 1 h | 5 m | 14.4 | 13.44 | page |
| slow burn | 5% | 6 h | 30 m | 6 | 5.6 | page |
| ticket | 10% | 3 d | 6 h | 1 | 0.93 | ticket, no page |

Threshold on the error ratio = burn rate x budget fraction. For 99.9% over 30 days the fast-burn alert fires when the 1 h and the 5 m error ratios both exceed 14.4 x 0.001 = 0.0144.

Generate recording rules and alerts:
```bash
python3 scripts/error_budget_calculator.py --target 99.9 --window-days 28 --format prometheus --service checkout \
  --error-ratio 'sum(rate(http_requests_total{job="checkout",code=~"5.."}[{w}])) / sum(rate(http_requests_total{job="checkout"}[{w}]))' \
  > rules/slo-checkout.yml
promtool check rules rules/slo-checkout.yml      # if the metrics stack's rule checker is installed
```
Output shape (recording rules named `level:metric:operations`, alerts built on them):
```yaml
      - record: slo:sli_error:ratio_rate1h
        expr: sum(rate(http_requests_total{job="checkout",code=~"5.."}[1h])) / sum(rate(http_requests_total{job="checkout"}[1h]))
        labels:
          service: checkout
      - alert: CheckoutErrorBudgetFastBurn
        expr: |
          slo:sli_error:ratio_rate1h{service="checkout"} > (13.44 * 0.001)
          and
          slo:sli_error:ratio_rate5m{service="checkout"} > (13.44 * 0.001)
        labels:
          severity: page
```
Fill in `runbook_url` before shipping the rules. For latency SLIs, the error ratio is `1 - (requests under threshold / all requests)` built from the histogram bucket for the threshold.

Skip burn-rate alerts for batch jobs and pipelines that are not always on (measure the SLI per run instead), for SLOs still in calibration, and for internal tools where a ticket is enough.

Why burn rate beats static thresholds: it stays calibrated as traffic grows, it scales with the target (99.99% needs sharper alerts than 99%), and every page maps to a promise users care about.

## Error budget policy

An SLO without a policy is a wish. The policy says what changes, automatically, in each state. Template: [../assets/error_budget_policy.md](../assets/error_budget_policy.md).

| State | Budget remaining | Actions |
|---|---|---|
| Healthy | > 50% | normal shipping; experiments and chaos per plan |
| Caution | 25-50% | extra review for risky changes; no new chaos outside planned windows; postpone non-essential migrations |
| Critical | < 25% | freeze risky deploys: only reliability fixes ship, each release needs owner sign-off; chaos and flag rollouts paused |
| Violated | exhausted | same day stop the bleeding (rollback, kill switch, scale); postmortem within 48 h; at least one follow-up shipped within 14 days; review the SLO within 30 days |

Recovery: stay in Critical until the burn rate has been below 1 for 7 consecutive days and postmortem follow-ups are shipped. Exceptions to a freeze (security fix, regulatory) need owner plus manager approval and are logged for the postmortem.

The budget turns "should we ship this?" from opinion into arithmetic: at 35% remaining, a risky launch goes behind a flag with a slow ramp whose abort criterion is the fast-burn alert.
