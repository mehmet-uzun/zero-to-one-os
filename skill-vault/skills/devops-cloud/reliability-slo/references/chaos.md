# Chaos experiments

Deliberately inject a realistic fault, bounded in blast radius and time, to test a written hypothesis about steady state. A chaos experiment without abort criteria is an outage by another name.

## Principles

1. Hypothesis about steady state: "When <fault>, <metric> stays within <tolerance>", not "let's see what breaks".
2. Realistic faults: slow or failing dependencies, lost instances, partitions, saturation, clock skew.
3. Production eventually, with a small blast radius; staging lacks production's failure modes, but start there while learning.
4. Repeat: one-off experiments teach little; schedule recurring ones.
5. Abort criteria written before the run.

## Ready to start?

All must hold, otherwise fix these first: monitoring can detect a steady-state breach; someone is on call during the run; a tool can inject and remove the fault; an SLO exists (so "good" is defined and the budget bounds the risk); postmortems are blameless; a sponsor will defend the practice after the first surprise.

Do not run during a release freeze, an active incident, peak events without explicit approval, a security disclosure, or when the team is already firefighting; never on systems without a steady-state metric or a boundable blast radius.

## The seven sections (`scripts/experiment_designer.py` enforces them)

| Section | Requirement |
|---|---|
| Hypothesis | names a specific fault, metric and tolerance; falsifiable |
| Steady-state metric | quantitative, user-relevant, readable in under 60 s, stable at baseline; measured for 5 minutes before injection |
| Attack | type, magnitude (a number, never "small"), duration, exact target |
| Blast radius | traffic share and population; checked against the error budget |
| Abort criteria | concrete thresholds, detectable in under 60 s, wired to an action |
| Rollback | how the fault is removed and how recovery is confirmed (within 2 minutes) |
| Learning question | the prediction, written before the run |

Standard abort criteria:

| Signal | Abort when |
|---|---|
| p99 latency | > 2x baseline |
| 5xx ratio | > baseline + 1 percentage point |
| 4xx ratio (excluding 401/404) | > baseline + 5 percentage points |
| conversion | < baseline x 0.95 |
| support tickets | > 3x baseline (escalate) |
| paging | any SEV1/SEV2 page |

## Blast radius against the error budget

```bash
python3 scripts/error_budget_calculator.py --target 99.9 --window-days 28 --format json > budget.json
python3 scripts/blast_radius_calculator.py --traffic-share 0.05 --user-pop 100000 --duration-min 15 \
  --availability-under-fault 0.95 --budget-json budget.json
```
- GREEN (< 1% of the budget): proceed. YELLOW (1-10%): reduce share or duration, or proceed with explicit owner sign-off. RED (> 10%): do not run.
- Start at 1% traffic share; grow only after three clean runs at the current level.
- The error budget policy pauses chaos in Caution, Critical and Violated states.

## Attacks and order

| Hypothesis pattern | Attack |
|---|---|
| what if a dependency is slow | latency |
| what if it fails | error injection |
| what if we run hot | CPU, memory, disk pressure |
| what if a node dies | kill one instance |
| what if peers cannot talk | network partition |
| what if a dependency is down | dependency failure |
| what if clocks drift | time skew |

Severity ladder, do not skip levels: small latency, low-rate errors, resource pressure, large latency or high error rate, single instance kill, single-peer partition, multiple instance kill, region partition or time skew, combinations. Combined attacks (latency plus CPU pressure, kill plus partition) find retry and timeout interactions; reduce the blast radius when combining.

Tooling: any fault-injection tool that can be removed instantly works: network delay injection, a fault-injection proxy, service-mesh faults, a stress tool, orchestrator pod deletion, a time-fault library. Open-source options exist for every attack type; a paid platform is not required.

## Time-boxing

| Experiment | Typical | Maximum |
|---|---|---|
| first time | 5 min | 10 min |
| familiar attack, new target | 15 min | 30 min |
| automated recurring | per schedule | 10 min per attack |
| game day | 1-2 h | 4 h |

## During and after

1. Announce in the team channel, on-call acknowledged, dashboards open.
2. Measure baseline for 5 minutes, inject, watch the abort criteria continuously.
3. On any abort criterion: stop the injection first (script it), confirm recovery; no recovery in 5 minutes means declaring an incident.
4. Write the postmortem the same day:
   ```bash
   python3 scripts/experiment_postmortem.py --plan plan.json --result-log results.txt \
     --follow-up "Lower payment client timeout to 800ms :: checkout on-call :: 2026-10-20"
   ```
   The results log is free text plus `key=value` lines the tool reads:
   ```
   outcome=held            # held | refuted | inconclusive
   aborted=false
   duration_actual_min=12
   learned=retry budget hides the extra 300 ms until the pool is exhausted
   surprised=p99 recovered in 40 s, not the predicted 2 min
   ```
   It refuses to pass (exit 1) without an outcome, a learning, a follow-up with an owner, and blameless wording. "Nothing surprised us" means the experiment was too gentle.

## Game days and maturity

Game day: pick a scenario (for example a primary database failover), list every dependent service that must keep working, plan one experiment per layer, schedule with stakeholders and on-call, run with a facilitator, keep a shared timeline, write one combined postmortem, track follow-ups to completion.

Maturity: manual staging one-offs, then weekly staging game days, then limited production experiments, then continuous bounded production experiments, then chaos triggered by deploys. Most teams should aim for limited production experiments within 6-12 months; the last level is rarely justified.

## Anti-patterns

No hypothesis; steady-state metric chosen during the run; no blast radius bound; no abort criteria; no on-call coverage; chaos only in development; one-off chaos; experiments that always pass (raise the magnitude) or always fail (lower it); experiments with no follow-up; blame in the postmortem.
