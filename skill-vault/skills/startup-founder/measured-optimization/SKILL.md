---
name: measured-optimization
description: "Fix a known slowdown with a measured loop: baseline, one-hypothesis variants, correctness gate, negative control, before/after proof; also slow test suites. Hızlandır, varyant, önce/sonra kanıtı, yavaş test."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Measured optimization

Turn "make it faster" into a bounded, measured loop that ends with a before/after proof. No optimization is claimed without numbers from the same command on both sides.

## When to use

- A request like "make it faster", "cut latency", "reduce memory", "speed up the test suite", including ambitious targets such as "20x faster".
- You already know which operation is slow (or can find out in step 3) and the job is to fix it and prove the fix.
- Several candidate implementations must be compared by repeated measurement.

## When not to use

- The cause of a slowdown is unknown and needs diagnosis first: do the profiling and root-cause work, then come back with a named bottleneck (a perf diagnosis skill, if available, owns that part).
- Load or capacity testing of a service (a load-testing skill owns that).
- Racing several full approaches in separate worktrees (an experiment-loop skill owns that).
- Whole-system runtime or language migration (a modernization skill owns that).
- Code that is not on a hot path and nobody has measured as slow: leave it alone.

## Before you start: write the brief

Do not touch code until these exist in writing (put them at the top of the ledger, see [variant ledger](references/variant-ledger.md)):

1. **Operation**: the exact user-visible action being optimized and its completion condition.
2. **Correctness gate**: the tests or output comparison that must stay green. If none exists, write one first.
3. **Metric**: wall time, p95 latency, throughput, memory (retained and transient separately), query count, cost per run, error rate.
4. **Baseline**: the current value, measured, not remembered.
5. **Search budget**: maximum variants, maximum time, maximum spend, maximum data impact.
6. **Measurement card** (below).

If the requested target is unrealistic, keep the ambition but keep the loop bounded. Report "best measured safe variant", never "global optimum", unless the search space was exhaustively covered.

### Measurement card

| Field | Decision |
|---|---|
| User operation | Exact action and externally observable completion condition |
| Workload | Fixed size, distribution, seed or constants; why it represents ordinary and tail use |
| Entry path | Production code path or built artifact actually used; only external boundaries mocked |
| Clock | What setup is included, cold or warm state, where timing starts and stops, what is excluded (say so, for example network or model latency) |
| Memory | Retained (intended objects still reachable) versus transient peak, baseline, GC policy |
| Verdict | Raw samples, the aggregate that decides (median, p95), noise floor, absolute and ratio limits |
| Behavior | The tests or snapshots that own correctness, and any permitted minor difference |

Rules for the card: the same input, validations and completion condition on both sides (a parse-and-discard baseline is not comparable with a validated, retained result). Use fresh processes and private temp dirs for cold samples; warm samples retain the cache deliberately and fixture setup must not secretly warm a cold scenario. Never copy real user data, paths or credentials into fixtures; generate fixed inputs from reviewed constants. Do not add a production export or copy the algorithm into a benchmark-only implementation just to measure it.

## Steps

1. **Measure the baseline.** Run the benchmark enough times to see the noise (at least 5 samples for anything under a second, 3 for longer). Record command, revision, runtime and platform, workload, raw samples, aggregate. Serialize against other CPU-heavy jobs and measure reference and candidate under comparable conditions.
2. **Attribute the cost across the whole path.** Instrument phases so you can say where time and resources go, not just in the obviously slow component. Use ad hoc inspection for quick questions and logged measurements (JSON lines or CSV in the ledger directory) so runs can be analyzed afterwards. Measure end-to-end latency separately from component phases: a fast component does not prove a fast operation.
3. **Static review before profiling.** Often reading the code finds it: wrong asymptotic complexity, wrong algorithm or data structure, repeated work, work in the wrong layer, directionally wrong architecture. Check these first; see [bottleneck catalog](references/bottleneck-catalog.md) for the common patterns and their evidence.
4. **Rank candidates.** For each: the production consumer, the repeated work, the expected complexity change, the smallest falsifiable intervention, and the behavior that must stay stable. A suspicious loop, an unused cache or a large file alone is not evidence of a bottleneck. Rank by observed cost, occurrence and confidence.
5. **Macro before micro.** Remove whole classes of work first (architecture, batching, caching with invalidation, query patterns, algorithm choice, data movement, parallelism). Spend more time here the further you are from the target. Micro-tuning only after the big inefficiencies are gone.
6. **One hypothesis per variant.** Change one causal factor at a time and run every variant on the same input shape. Log it in the ledger before running.
7. **Gate on correctness.** A variant that fails the correctness gate, a safety check or reproducibility is eliminated, whatever its speed.
8. **Compare to the last accepted winner**, not just to the previous run. Keep a holdout or replay check so the winner is not overfit to the benchmark input.
9. **Negative control.** Tighten the assertion or budget that protects the win and confirm it fails on the original code (or on a controlled reintroduction of the removed cost). A threshold so loose that the regression passes is no protection; a budget below the measured noise floor is flaky.
10. **Apply the rules** below, then codify the winner as a script, test, config or documented runbook entry.
11. **Re-run baseline and winner** with the same command to confirm the delta, then write the report.

## Rules

- A change that adds complexity must deliver at least a 2x improvement on the measured metric to be kept.
- Do not optimize code that is not on a hot path unless explicitly asked.
- Reject the optimization when the end-to-end gain disappears, when a typical workload regresses materially, or when cancellation, retention, durability or ordering cannot be explained and tested. Record the rejected hypothesis in one line and move on.
- Faster execution with unbounded retention is not a win. Report retained memory with intended objects reachable, and transient pressure separately.
- Never reach a number by silently truncating data, skipping validation, disabling invariants or changing lifecycle semantics. State any deliberate minor behavioral difference and verify it with the owning test.
- Stop the search when improvement is within noise, correctness fails, cost exceeds the budget, or the search changes more variables than it can explain.
- No claim without before/after evidence from the same command and machine class.
- Prefer standard-library solutions over custom ones, and measured gains over clever code.

## Variant ledger

Keep the ledger in a file (for example `.perf/ledger.md`), not in the conversation. Append before and after every run: variant name, hypothesis, command, samples, aggregate, correct yes or no, decision. Because it is on disk, it survives context compaction and lets a later session resume at the next unrun variant by reading it. Template and state-file layout: [variant ledger](references/variant-ledger.md).

## Slow test suites

When the thing being optimized is a test run, measure these separately with the same command, then attack the largest, clearest root first: see [slow test suites](references/slow-test-suites.md). In short: wall time, test body time, import or setup time, CPU user/system, and max RSS; do not call RSS growth a leak without retainer evidence; do not delete a slow integration test unless the exact production composition is extracted into a named helper that is itself tested.

## Verification

The work is done only when all of these hold:

- The correctness gate passes after the change, run fresh.
- The baseline and the winner were both re-run with the identical command, and the table below is filled with real numbers.
- The negative control was executed and failed on the old behavior.
- The ledger lists every variant tried, including rejected ones with the reason.
- Anything not measured is marked "not measured" in the report.

## Report format

Workload, then before/after absolute values and ratio, then memory semantics (retained versus transient), then behavior evidence, then negative control, then exact commands run, then exclusions and a short ranked follow-up list.

| Metric | Before | After | Gain |
|---|---:|---:|---:|
| Wall time (median of N) | Xs | Ys | -Zs (P%) |
| p95 latency | X ms | Y ms | P% |
| Max RSS | X MB | Y MB | P% |
| CPU user/sys | X/Y s | A/B s | explain |

For each accepted change present: **Before** (relevant snippet), **After**, **Rationale** (why faster, by how much, measured), **Trade-offs** (complexity, memory, behavior).

## Pitfalls

- Optimizing the wrong metric, or a convenient subset of the workload.
- A synthetic workload that stresses a different operation than users run (count of tiny identical items versus bytes versus tail sizes are different cost drivers).
- Fixture setup warming a "cold" scenario; comparing different validation on each side.
- Picking a lucky run, or widening a budget to hide a regression.
- Treating a local timing as proof of CI stability; calibrate budgets on the machine class that will enforce them, as source constants, not environment overrides.
- Caches without explicit invalidation, bounded retention and disposal ownership; do not cache expanded results merely to flatter a repeated benchmark.
- Several changes in one variant, so the win cannot be attributed.
- Letting the loop run unbounded. The budget in the brief is binding.
