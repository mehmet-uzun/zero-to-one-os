---
name: inventory-operations-analytics
description: "Inventory and operations decisions under variability: safety stock and reorder point, ABC-XYZ segmentation, OTIF, queue simulation. Emniyet stoğu, yeniden sipariş noktası, stok segmentasyonu, kuyruk simülasyonu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Inventory and operations analytics

Support operations decisions with data when demand, lead time or service is variable: size safety stock and reorder points with assumption checks and an empirical stress test, tie the portfolio to policy by value and variability, measure delivery performance with an honest metric ladder, and answer queue and capacity questions with a bounded, replicated discrete-event simulation. Every number comes with the assumption that makes it trustworthy or not.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

## When to use

- "How much safety stock?", reorder point, service level targets, cycle service vs fill rate, cost of higher service.
- Which SKUs deserve forecasting effort, a 9-box, rationalization shortlist.
- Delivery performance, OTIF, late orders, "why do customers complain when on-time is high".
- Capacity, staffing, buffer or queue questions where variability, finite waiting room, priorities or multi-stage flow matter.
- Replenishment mechanics (min/max, EOQ, periodic review), promotion and seasonal inventory decisions.

## When not to use

- Scoring forecast accuracy, bias or forecast value added: use `ml-model-evaluation`. This skill only consumes the demand class it produces.
- Statistical tests on an experiment or A/B result: `statistical-analysis` or `experiment-study-design`.
- General KPI movement diagnosis for a weekly report: `kpi-diagnosis-reporting`.
- Profiling or cleaning a raw dataset before any of the above: `data-profiling-quality` first.
- A closed-form queue formula is enough (single stage, Poisson arrivals, no capacity limits): compute it, no simulation needed.

## Required data and first questions

| Module | Data |
|---|---|
| Safety stock | Per-SKU demand history (`sku`, `period`, `qty`, 12+ periods), lead time with its variability if known, service target |
| Segmentation | Same history plus unit value or cost |
| OTIF | Order rows: requested, promised and actual delivery dates, completeness, cancelled flag |
| Simulation | Arrival and service data or assumptions, resource counts, rules, the decision being supported |

Ask early: **which service does the target mean?** Cycle service (probability of no stockout per replenishment cycle) or fill rate (share of units served). Contracts usually mean fill rate; the textbook formula computes cycle service. Also confirm the time unit and demand bucket.

## Steps

1. **Pick the module** from the question (safety stock, segmentation, OTIF, simulation) and run the data-quality gate first: duplicate rows, missing periods, impossible values (negative quantity, delivery before order). Report each finding; do not clean silently.
2. **Classify demand once, use it everywhere.** Per SKU: mean, CV, zero-period share. Classes: smooth (CV < 0.5), erratic (CV 0.5 to 1.0, few zeros), intermittent (over about 25% zero periods), lumpy (CV >= 1.0 or intermittent with large spikes). State thresholds and adjust to natural breaks in the CV histogram. Intermittent and lumpy items are Z regardless of arithmetic.
3. **Safety stock and reorder point.**
   - Formula: SS = z * sigma_d * sqrt(LT); ROP = mu_d * LT + SS, with demand and lead time in the same period units.
   - Lead time varies: SS = z * sqrt(LT * sigma_d^2 + mu_d^2 * sigma_LT^2). Ignoring lead-time variance is the most common silent understatement; a lead-time CV above 0.3 can raise the need by 40 to 60%.
   - Periodic review adds the review period: use sqrt(LT + R).
   - Sigma over a window with trend or seasonality inflates SS everywhere: deseasonalize, or use forecast-error sigma when a forecast exists.
   - **Stress-test the result** by replaying real history, reporting achieved cycle service and achieved fill rate separately. Zero-demand windows pass cycle service for free, so fill rate is the honest figure on intermittent items. Run:
     `python3 scripts/safety_stock_stress.py demand.csv --lt 2 --lt-sd 0.5 --service 0.95` (add `--json` for machine output). It prints mu, sigma, CV, class, SS, ROP, achieved cycle service and fill rate, a trust flag, the cost of nines (90, 95, 98, 99%) and a units reconciliation against the raw CSV.
   - **Show the cost of nines.** Service targets are pricing decisions: 95% to 99% nearly doubles safety stock.
   - Recommend per class, not globally: formula is fine for X; formula plus empirical check for Y; for Z use quantile or empirical sizing, or change the policy (make-to-order, lead-time reduction, expediting), not a bigger z. Unknown sigma (new item): borrow 3 to 5 analog items and add a 20 to 30% buffer for the first 8 weeks.
   - Without lead-time history, label the lead-time treatment as an assumption in the footnote.
4. **Segmentation (ABC-XYZ).** ABC on annual value, XYZ on CV, 9-box with counts and value share, policy per cell, and the attention and buffer-money reallocation. Details, policy table and pitfalls: [references/abc-xyz.md](references/abc-xyz.md).
5. **Delivery performance (OTIF).** Compute the ladder from tolerant to strict (promised with tolerance, promised zero tolerance, requested, OTIF at order level, OTIF with cancellations in the denominator), explain each drop, decompose by the widest dimension, report the tail (4+ days late, worst decile), measure sales padding as promised minus requested. Details: [references/otif.md](references/otif.md).
6. **Replenishment mechanics and promotion or season rules** (inventory position, min/max, EOQ rounding, periodic review, service level by segment, forecast method by pattern, lift, post-promo dip, markdown by sell-through, slow-mover exit): [references/replenishment-policy.md](references/replenishment-policy.md).
7. **Simulation.** State the estimand, write the conceptual model, bound every run, use separate seeded streams, verify against an analytic benchmark, run independent replications, build intervals across replications, disclose unfinished entities and warm-up. Full method, SimPy semantics and the bundled bounded scripts (config validator, scenario runner, replication runner, trace summarizer, resource monitor): [references/discrete-event-simulation.md](references/discrete-event-simulation.md).
8. **Write the answer** in the output format below, then reconcile.

## Output format

- Safety stock: per-SKU or per-class table (mu, sigma, CV, class, SS, ROP, achieved cycle service, achieved fill rate); a trust statement per class ("formula reliable here, optimistic here, use X instead"); the cost-of-nines table for the discussed range; an assumption footnote (service definition, lead-time treatment, sigma source).
- Segmentation: the 9-box (counts and value share), policy per occupied cell, one reallocation paragraph, rationalization shortlist.
- OTIF: ladder table (definition, result, delta, cause), three finding sentences (what moved, where it concentrates, what decision it needs), a definitions footnote (anchor date, tolerance, in-full rule, cancellation treatment).
- Simulation: estimand, assumptions, seed manifest, replication count, interval per metric (point estimate, half-width, confidence), warm-up and unfinished-entity handling, validation evidence, scenario-contrast wording (never causal).

## Verification

- Safety stock: the replay's total units demanded equals the raw data sum (the script prints the reconciliation); recompute one SKU's SS by hand.
- Segmentation: cell value shares sum to 100%; two SKUs spot-checked against their raw series.
- OTIF: the headline recomputed directly from raw rows in one pass matches the table; if not, stop and find out why.
- Simulation: a conservation identity holds (arrivals = completed + rejected + unfinished), the analytic benchmark agrees within the interval, rerunning with the same seeds reproduces the output exactly.
- Any claim of the form "this fixes it" or "this causes that" from a simulation or a descriptive table is rewritten as a conditional scenario statement.

## Pitfalls

- Cycle service quoted where the contract says fill rate: a penalty clause waiting to be found.
- Normal-formula safety stock on lumpy demand understates risk exactly on the items that hurt most.
- One global service target for the whole portfolio; targets should follow criticality and margin.
- ABC on quantity when unit values differ 10x or more; self-inflicted variability (batching, month-end pushes, promotions) reported as a demand fact.
- Cancelled orders leaving the OTIF denominator; line-level averaging instead of order-level in-full; promised-date anchors hiding padding.
- A single simulation run presented as the answer, within-run customer waits used for a confidence interval, or a finite day called steady state.
- Simulation: a time horizon does not stop a zero-delay `timeout(0)` loop (add an event cap, wait on state-change events); customer means after warm-up are completion-censored; same-timestamp priority or event-ID decreases in a trace are not scheduler bugs.
- Reordering on on-hand instead of inventory position.
- Classifications rot: rerun quarterly and track cell migrations.

## Requirements

- Safety stock script, replication of formulas and tables: `python3` 3.9+ and the standard library only.
- Simulation scripts: Python 3.10+, `simpy==4.1.2` for runs (`uv pip install "simpy==4.1.2"`); validation and trace summaries work without it; the runner scripts reject any other SimPy version. Tests: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest tests -q` (needs `pytest` and SimPy 4.1.2). No paid service, no network access.
- Check the bundled scripts: `python3 scripts/safety_stock_stress.py --help`, `python3 scripts/validate_simulation_config.py config.json`.

## References

- [references/abc-xyz.md](references/abc-xyz.md): value and variability segmentation, 9-box policy table
- [references/otif.md](references/otif.md): metric ladder, gap decomposition, tail analysis
- [references/replenishment-policy.md](references/replenishment-policy.md): reorder logic, service level by segment, forecast method by pattern, promotion and season rules
- [references/discrete-event-simulation.md](references/discrete-event-simulation.md): simulation study method, SimPy semantics, bundled scripts and schemas
