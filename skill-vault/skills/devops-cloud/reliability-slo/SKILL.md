---
name: reliability-slo
description: "Define SLIs, SLOs and error budgets, multi-window burn-rate alerts, cut alert noise, design operator dashboards, run chaos experiments and backup restore drills. Türkçe: SLO tanımlama, error budget, alarm gürültüsü, servis izleme panosu, kaos deneyi, geri yükleme tatbikatı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Reliability and SLOs

Turn "is the service reliable enough?" into numbers users would agree with: an SLI from the user's point of view, an SLO set from measured data, an error budget with a policy that changes behavior, multi-window burn-rate alerts instead of noisy thresholds, dashboards that answer operator questions, and chaos experiments and restore drills that test the promises safely. The error budget is the common currency for all of them.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/error_budget_calculator.py --help`.

## When to use

- Defining or reviewing an SLO, SLI, error budget or error budget policy for a service or user journey.
- Writing burn-rate alerts or recording rules from an SLO.
- On-call is drowning in alerts, alerts fire without action, or a service has gaps in alerting.
- Building or cleaning up a service's operations dashboard (golden signals, RED, USE).
- Planning a chaos experiment or game day, sizing its blast radius, or writing its postmortem.
- Designing backups for recoverability, or running and reporting a restore drill against RTO and RPO.

## When not to use

- Adding the instrumentation itself (spans, metrics, log fields, OpenTelemetry setup): telemetry-instrumentation.
- Checking whether production is healthy right now or after a deploy: the prod-health-check agent recipe.
- Running a live incident or writing an incident postmortem: the `/incident-response` command.
- Rollout abort criteria and kill switches for a specific deploy: safe-deploy (it consumes the burn-rate thresholds from here).
- Business KPI or metrics dashboards for non-operational audiences: the live KPI dashboard method.
- Load and capacity testing: the performance profiling method.

## Steps

### SLO (core)

1. **Pick the journey and the SLI.** Name the user journey ("customer completes checkout"). Choose the SLI type (request success, latency, availability time, freshness, correctness) with the user test: when it goes bad, does a user notice? Write it as good events / valid events with exclusions (health checks, bots, synthetic and internal traffic) and the measurement point. Never CPU or memory. Guide: [references/slo-design.md](references/slo-design.md).
2. **Measure before choosing a target.** Get at least 30 days of the SLI. Do not present assumed baselines or placeholder numbers as results; if data is missing, say so and instrument first.
3. **Render the SLO.**
   ```bash
   python3 scripts/slo_designer.py --service checkout --sli-type request-success-rate --target 99.9 --window-days 28 \
     --owner "checkout on-call" --user-journey "customer completes checkout" --policy-doc docs/slo/policy.md --measured 99.93
   ```
   Exit 1 means a required field is missing or the target is above what the system sustained. Default window 28 days. Template: [assets/slo_template.yaml](assets/slo_template.yaml).
4. **Compute the budget and generate alerts.**
   ```bash
   python3 scripts/error_budget_calculator.py --target 99.9 --window-days 28
   python3 scripts/error_budget_calculator.py --target 99.9 --window-days 28 --format prometheus --service checkout \
     --error-ratio '<good/valid error-ratio PromQL with {w} as the range>' > rules/slo-checkout.yml
   ```
   Three rules: fast burn (2% of the budget in 1 h, 5 m short window, page), slow burn (5% in 6 h, 30 m short window, page), ticket (10% in 3 d, 6 h short window). Fill in `runbook_url`, then validate with the rule checker of your metrics stack (`promtool check rules`). Details: [references/error-budget.md](references/error-budget.md).
5. **Write the error budget policy** from [assets/error_budget_policy.md](assets/error_budget_policy.md): Healthy > 50%, Caution 25-50%, Critical < 25% (freeze risky deploys, owner sign-off), Violated (stop the bleeding, postmortem in 48 h).
6. **Review gate.**
   ```bash
   python3 scripts/slo_review.py --slo-doc docs/slos/
   ```
   The SLO is live only with 0 FAIL. Review quarterly: tighten if the budget never burns, loosen or invest if it always does.

### Alert noise and coverage

7. Export the rules (JSON, or YAML with PyYAML), run the report first and review it with on-call; apply only agreed changes, then optionally write the mechanical fixes:
   ```bash
   python3 scripts/alert_optimizer.py --input rules.json --history history.json
   python3 scripts/alert_optimizer.py --input rules.json --output rules.optimized.json
   ```
   Page on symptoms, not causes; every alert has a severity, an owner and a runbook link. Measure pages per shift and the actionable share over one full on-call rotation and iterate. Thresholds and hygiene: [references/alerting.md](references/alerting.md).

### Dashboards

8. Build the board around four questions: is it healthy, where is the bottleneck, what changed, what should I do.
   ```bash
   python3 scripts/dashboard_generator.py --service checkout --type api --slo-target 99.9 --format grafana --output checkout.json
   ```
   Replace metric names with the service's real ones, import, confirm every panel shows live data, remove panels that answer no question, commit the JSON. Guide: [references/dashboards.md](references/dashboards.md).

### Chaos experiments

9. Check readiness (monitoring, on-call, SLO, blameless culture), then design, size, run, learn:
   ```bash
   python3 scripts/experiment_designer.py --target checkout --attack latency --hypothesis "..." --steady-metric "..." \
     --blast-radius "5% of traffic" --abort-if "p99 > 1000ms OR 5xx > baseline + 1pp" --owner "..." --format json > plan.json
   python3 scripts/error_budget_calculator.py --target 99.9 --window-days 28 --format json > budget.json
   python3 scripts/blast_radius_calculator.py --traffic-share 0.05 --user-pop 100000 --duration-min 15 --budget-json budget.json
   python3 scripts/experiment_postmortem.py --plan plan.json --result-log results.txt --follow-up "action :: owner :: due"
   ```
   The plan exits 1 (DO NOT RUN) without a steady-state metric, blast radius, owner or numeric abort criteria. Run only GREEN (or YELLOW with owner sign-off), start at the bottom of the severity ladder, stop the injection on any abort criterion. Record results as `outcome=`, `learned=` and similar `key=value` lines for the postmortem. Guide: [references/chaos.md](references/chaos.md).

### Restore drills

10. Define RPO and RTO, apply 3-2-1-1-0 with an immutable copy, and prove recoverability on a schedule:
    ```bash
    python3 scripts/restore_verify.py manifest --source /srv/data --out manifest.json        # at backup time
    python3 scripts/restore_verify.py check --restored /scratch/srv/data --manifest manifest.json --sample 200 --duration-min 42 --rto-min 60
    ```
    Guide and report format: [references/restore-drills.md](references/restore-drills.md).

## Verification

- `slo_review.py` reports 0 FAIL for every SLO document; each has owner, journey, precise SLI, target from measured data, window, budget and policy link.
- Generated rule files parse and pass the metrics stack's rule check; the fast-burn alert was exercised (rule unit test, or a staging fault that drives the error ratio over the threshold) and routed to the right receiver.
- `alert_optimizer.py` shows no HIGH findings, and after one on-call rotation the actionable share of pages went up (numbers recorded).
- The dashboard imports cleanly and every panel renders live data; each panel's description states its question.
- Chaos: plan exit 0, blast radius GREEN/YELLOW recorded, postmortem exit 0 with at least one owned follow-up.
- Restore drill: `restore_verify.py check` exit 0 with RTO met, database-level checks passed, report filed.
- Tool self-checks: `python3 scripts/alert_optimizer.py --self-test` and `python3 scripts/slo_review.py --sample` (expected to exit 1 with FAIL findings on the flawed sample).

## Pitfalls

- 99.99% copied onto every endpoint; SLO target equal to the SLA; targets the system never sustained.
- CPU or memory as the SLI; counting bots and health checks in the denominator.
- Single-window alerts on error rate; alerts without `for`, severity or runbook; paging on causes.
- No error budget policy, or a policy nobody follows when the budget burns.
- Floating-point noise in generated thresholds (the calculator rounds; hand-written rules should too).
- Dashboards built from the metric list instead of questions; panels with no unit; "no data" panels left in.
- Chaos without abort criteria, without on-call, or with a blast radius bigger than the remaining budget; blame in postmortems.
- Backups never restored; keys or credentials that die with production; pruning that fights the immutability lock.

## References

- [references/slo-design.md](references/slo-design.md): SLI types, precise definitions, target and window selection, ownership.
- [references/error-budget.md](references/error-budget.md): budget table, burn-rate thresholds, generated rules, policy states.
- [references/alerting.md](references/alerting.md): principles, starting thresholds, rule hygiene, noise reduction loop, observability cost.
- [references/dashboards.md](references/dashboards.md): operator questions, golden signals, RED, USE, panel sets, checklist.
- [references/chaos.md](references/chaos.md): readiness, seven sections, blast radius, severity ladder, game days.
- [references/restore-drills.md](references/restore-drills.md): 3-2-1-1-0, immutable copies, drill procedure, report.

## Requirements

- `python3` (stdlib) for all scripts in `scripts/`; run each with `--help`. PyYAML is optional (only to read YAML rule files directly).
- Optional, all available as open-source and self-hostable: a metrics and alerting stack that speaks PromQL with its rule checker, a dashboard tool that imports JSON, a fault-injection tool for chaos, a backup tool and S3-compatible storage with object lock for drills. No paid service is required.
