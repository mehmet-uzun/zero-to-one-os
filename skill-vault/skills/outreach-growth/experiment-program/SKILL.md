---
name: experiment-program
description: "Design, size and read live A/B or split tests: pre-registered hypothesis, sample size and duration, SRM check, significance readout, holdout, ICE backlog, experiment ledger. A/B testi, örnek büyüklüğü, deney sonucu okuma, deney defteri. Genel istatistik analizi değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Experiment program

Design tests that can be trusted, read them without fooling yourself, and turn each result into a reusable lesson.

## When to use
- Comparing two or more versions of a page, flow, email, ad angle, price or feature and wanting to know which is better.
- Sizing a test ("how long must this run?"), checking a running test, or reading a finished one.
- Building a backlog, an experiment ledger, or a monthly experimentation cadence.
- Building assignment, holdout or guardrail machinery (see `references/experiment-ledger.md`, engineering mode).

## When not to use
- General statistics or causal analysis on observational data: use a data-science method.
- Deciding what to test on a page: use the conversion-optimization skill, then come back here to run it.
- Tracking and event implementation: use a measurement skill; this skill assumes the metric is measurable.

## Steps
1. **Context.** Ask only what is missing: change being considered and why, baseline rate of the exact metric, eligible traffic per day, constraints, earlier tests on this surface (search the ledger first).
2. **Pre-register** using the template in `references/test-templates.md` before anything launches: decision, causal hypothesis ("Because [data], we believe [change] will cause [outcome] for [audience]; we will know when [metric]"), randomization unit, population and exclusions, primary metric, secondary and guardrail metrics, MDE, stopping rule, analysis plan, decision thresholds.
3. **One decision surface per test.** Change a single thing unless the design explicitly estimates interactions. The variant must be bold enough to reach the MDE and true to the hypothesis. Vary meaningful angles (message, offer, layout, proof), not word swaps.
4. **Size it.** Run `python3 scripts/sample_size.py --baseline <rate> --mde <relative lift> --daily-traffic <n> [--variants k]` and paste the output into the plan. Do not eyeball it. Disclose approximations. Minimum 7 days, whole weeks, cap 4-8 weeks. If the duration is out of reach apply the options in `references/sample-size-guide.md`.
5. **Interference check.** Overlapping experiments on the same unit (use mutual exclusion), platform learning phases and experiment tools, conversion lag, seasonality or promotions, network effects, and measurement quality. Resolve or record each.
6. **Traffic and implementation.** 50/50 by default; 90/10 or 80/20 or a ramp to limit risk. Sticky assignment. Server-side avoids flicker; client-side is faster to ship. Verify tracking in every variant before launch.
7. **While running.** Monitor faults, segment quality and guardrails only. No peeking to stop on a favorable gap, no mid-test edits, no new traffic sources. Run `python3 scripts/readout.py srm --counts <n_a> <n_b>` on a schedule; an SRM failure (p<0.001) means assignment is broken: stop and fix, do not read effects.
8. **Read out.** First verify assignment integrity and data completeness. Then:
   - Binary metric: `python3 scripts/readout.py rate --control <n>:<conv> --variant <n>:<conv> --min-lift 0.05 [--correction bh]`.
   - Skewed or continuous metric: `python3 scripts/readout.py mean --control a.txt --variant b.txt` (bootstrap CI).
   - Check: sample reached target; adjusted p and the CI, not only p; effect size against the MDE; secondary metrics consistent; guardrails; only the pre-planned segments (mobile vs desktop, new vs returning); conversion lag.
9. **Decide** with the table below. Winners need significance and the minimum lift. Do not call underpowered noise a winner and do not generalize beyond the tested population.
10. **Record.** Append to `experiments/ledger.jsonl` (`scripts/ledger.py add`) with the lesson, reusable pattern and where else it may apply. Add follow-up ideas to the backlog scored with ICE.
11. **Program rhythm.** Weekly health check, bi-weekly conclusions, monthly velocity review and backlog refill, quarterly playbook audit (details in `references/experiment-ledger.md`).

| Result | Decision |
|---|---|
| Significant winner, lift above MDE floor, guardrails clean | Promote; schedule a holdout or readback |
| Significant loser | Keep control, record why |
| No significant difference | More traffic, a bolder variant, or stop and decide qualitatively |
| Mixed signals | Check guardrails and pre-planned segments; run a follow-up, do not cherry-pick |
| SRM or data fault | Invalid test; fix and rerun |

## Verification
- The plan contains the script-generated sample size and a dated analysis day, written before launch.
- SRM check ran on the final counts and passed.
- The readout reports adjusted p, CI, lift against the MDE and guardrail results.
- The ledger entry exists and `scripts/ledger.py search` finds it.
- `python3 scripts/test_experiment_scripts.py` passes if the scripts were modified.

## Pitfalls
- Stopping early on a good-looking gap (inflates false positives).
- Testing many metrics or arms with no correction.
- Changing several things at once, then claiming to know which worked.
- Using a site-wide baseline instead of the surface's own.
- Segment fishing after a flat result.
- Treating a side-by-side run without randomization as an experiment.
- Promoting on low volume, dirty attribution, or because the author liked the variant.
- Re-running tests the ledger already answered.

## Requirements
Python 3 standard library only. Optional: numpy/scipy for other analyses. The experiment or feature-flag tool is the user's choice. Metric correctness depends on a sound measurement setup.

## References
- [references/test-templates.md](references/test-templates.md): pre-registration, checklist, readout, backlog row
- [references/sample-size-guide.md](references/sample-size-guide.md): tables, duration rules, low-volume signals
- [references/experiment-ledger.md](references/experiment-ledger.md): ledger schema, ICE, cadence, promotion rules, engineering mode
