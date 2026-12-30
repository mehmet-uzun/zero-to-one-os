# Experiment ledger, readback and engineering mode

## Ledger: `experiments/ledger.jsonl`
One JSON object per concluded experiment, appended with `scripts/ledger.py add`. Fields:
`id, date (GGAAYY), hypothesis, surface, variants, primary_metric, result (winner|loser|inconclusive), lift, ci, p, guardrails, segment_deltas, lesson, pattern, apply_to, status (implemented|parked|needs-follow-up|rolled-back|unproven)`.

Before designing a new test run `ledger.py search --file experiments/ledger.jsonl <keywords>`. Pull the 3 most similar entries; build the new variant from their lessons and cite the entry id as the rationale. Do not re-run a test already answered conclusively on the same surface and audience.

`ledger.py backlog` ranks `experiments/backlog.json` by ICE (Impact, Confidence, Ease, each 1-10, mean). Confidence comes from data, not gut. Re-score monthly. `ledger.py velocity` prints win rate; sustained rates above about 30% usually mean timid hypotheses.

## Hypothesis sources
Analytics drop-offs and weak segments; customer research; competitor patterns; support tickets; heatmaps and session recordings; past "significant loser" tests (they point at new angles).

## Program cadence and targets
| Cadence | Action |
|---|---|
| Weekly (30 min) | Check running tests for technical faults and guardrails; stop on significant guardrail harm; never call winners early |
| Bi-weekly | Conclude finished tests, update ledger, launch the next from the backlog |
| Monthly (1 h) | Velocity, win rate, cumulative lift; refill backlog (target 20+ ideas); re-score ICE |
| Quarterly | Audit the playbook: which patterns are scaled, which funnel areas are under-tested |

Typical targets: 4-8 launches per month, win rate 20-30%, test length 2-4 weeks.

## Readback and promotion rules
Every promoted change records: change, owner, baseline window, candidate window, source systems, primary and secondary metrics, confounders, decision, next readback date.

Promote only if the candidate beats baseline on the primary metric (or exposes a repeatable audience signal) and downside metrics are not meaningfully worse. Do not promote on: low volume, dirty attribution, seasonality or unrelated campaigns, a failed data connector, or "the author liked it". Decisions: promote, keep testing, rollback, unproven.

## Engineering mode (building the machinery)
- Deterministic assignment: `bucket = hash(experiment_id + ":" + unit_id) mod 10000`; same unit, same arm across sessions and devices. Test it by assigning one id 1000 times.
- Mutual exclusion groups for experiments touching the same surface; holdout group (for example 5%) kept out of all experiments to measure cumulative lift.
- Feature flags with kill switch, gradual ramp and targeting rules; client flag evaluation under 10 ms.
- Validate events against the tracking plan schema; reject events missing required properties instead of storing nulls.
- Guardrail automation: pause when a guardrail breaches its pre-set threshold (for example error rate +0.5 points, page load +100 ms). Test with synthetic degraded data.
- SRM alarm on every running test (`readout.py srm`).
- Multiple comparisons: correct across arms and metrics (Bonferroni, or Benjamini-Hochberg for many metrics).
- A second person reviews the conclusion before shipping; self-serve interpretation drifts toward the hoped-for answer.
- Attribution beyond last touch (linear, time-decay, position-based) belongs in the measurement skill, not in test readouts.
