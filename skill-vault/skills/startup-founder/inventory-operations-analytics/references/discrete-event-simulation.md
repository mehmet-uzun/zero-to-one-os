# Discrete-event simulation for queues and capacity

Use when a capacity, buffer, staffing or queue question has variability that an analytic formula cannot handle (finite waiting room, priorities, preemption, breakdowns, multi-stage flow, shared resources). Do not simulate when a closed form is adequate: check it first and keep it as the verification benchmark.

SimPy supplies an event scheduler and resource primitives. It does not choose a valid conceptual model, input distribution, warm-up, run length, replication count or estimand. Those are study-design decisions made in the steps below.

## Requirements

- Python 3.10+ for the bundled scripts (tests: add `pytest`), `simpy==4.1.2` for anything that executes a simulation (`uv pip install "simpy==4.1.2"`; the scripts print this command if SimPy is missing). SimPy itself has no runtime dependencies.
- `--help`, `validate_simulation_config.py` and `event_trace_summary.py` work without SimPy.
- Pin the SimPy version in the report; versioned docs matter because the development docs can describe unreleased behavior.

## Steps

1. **State the purpose and the estimand.** The decision, system boundary, entities, resources, outputs, one time unit, and whether the study is terminating (a natural end: closing time, order completion) or steady state (long-run average). A finite operating day is not steady state because it has many events.
2. **Write the conceptual model first**: assumptions, distributions and their provenance, routing, priorities, initial conditions, omitted mechanisms. Use a unit table (clock unit, interarrival unit, service unit, throughput conversion). SimPy time is unitless, so an inconsistent unit gives a valid-looking wrong model.
3. **Bound every run** with explicit time, entity, event and replication caps. Never call `env.run()` with no end on a model that contains a recurring process. A time horizon alone does not stop an endless `yield env.timeout(0)` loop because simulation time never advances: add an event-count or no-time-progress guard, and wait on a state-change event instead of zero-delay polling. `env.run(until=number)` is half-open: ordinary events scheduled exactly at that time are not processed, and unfinished entities are not drained. Decide how to treat them: censor and report them, stop arrivals at closing and drain, or end on an explicit completion event. These answer different questions.
4. **Separate random streams**: one local `random.Random` per stochastic source (arrivals, service, failures), derived from a recorded base seed and replication index. Avoid module-global `random.seed()`. Keep a seed manifest. Hash-derived seeds give deterministic separation, not a proof of independence; for large or high-stakes experiments use a generator with tested stream or jump facilities.
5. **Instrument deliberately.** Observe state after the transition of interest. Time-weight averages (area under the post-transition state path divided by elapsed time) instead of averaging event-time samples. Add initial and final samples and close the last interval at the horizon. Test that monitor-on and monitor-off runs have identical event order. Do not touch `env._queue` or other private attributes outside an isolated, pinned wrapper.
6. **Verify the implementation**: deterministic traces and event-order assertions, conservation identities (arrivals = completed + rejected + unfinished), degenerate and extreme cases, and an analytic benchmark where the assumptions match (for example M/M/1 mean wait in queue Wq = rho / (mu - lambda); M/M/c with Erlang C). Passing tests are evidence about the code, not the real world.
7. **Validate the model** for its stated purpose: expert face validation, comparison with historical or holdout system data, graphical and statistical comparison, sensitivity to uncertain inputs. Predeclare the accuracy that is good enough.
8. **Run independent replications.** Customers in one run share queues, so within-run observations are dependent. The independent unit is a complete replication with its own streams. Reset state and counters for each. Use at least 2 (the bundled runner refuses a one-run interval), and choose the count from the precision needed and a pilot, not a magic number.
9. **Make intervals across replications**: mean +- t(n-1, 1-alpha/2) * s / sqrt(n) over replication-level estimates. State estimand, n, confidence level, point estimate, half-width, warm-up and run length, and how unfinished entities were handled. Never feed all customer waits from one run into an IID t interval; it can badly understate variance. For one long run use batch means or another method with diagnostics.
10. **Warm-up (steady state only).** Estimate it in a pilot with several replications and a documented rule (Welch-type graphical analysis); apply the same deletion to every production replication; make the post-deletion run much longer than the warm-up; check sensitivity to longer warm-up and run length. State the window rule (arrivals after warm-up, departures after warm-up, entities fully contained, or clipped time integral): they estimate different quantities. The bundled scripts use: throughput counts all departures in `[warm_up, horizon)`; loss is rejections over arrivals in that same window; customer means use customers who arrive at or after warm-up and finish before the horizon (completion-censored, so not an unbiased estimate for all arrivals); resource integrals are clipped to the window.
11. **Compare alternatives** with paired replications. Common random numbers (same source-specific streams in both alternatives, aligned by replication) can reduce the variance of the difference; analyze the paired differences.
12. **Report** objectives, model logic, data provenance, experiment design, implementation and code access: conceptual model, exact config, SimPy and Python versions, seed manifest, warm-up, horizon, caps, replication-level raw outputs, validation and sensitivity evidence.

## Causal wording

A simulation computes the consequences of its encoded assumptions. Changing a parameter and seeing an output change is a model-based scenario contrast, not an identified causal effect in the real system. Write: "Under the specified arrival, service, routing and capacity assumptions, the simulated scenario produced ...". Separate Monte Carlo uncertainty (finite replications), parameter uncertainty, structural uncertainty and validation discrepancy: a replication interval addresses only the first.

## Core SimPy semantics

| Topic | Rule |
|---|---|
| Ordering | Events process by time, then priority, then insertion order; same-time ties are FIFO and deterministic. This orders the queued events only: a callback can insert an urgent event at the current time, so a processing trace may show decreasing priority or event ID within one timestamp. |
| Process | A generator that yields events; register it with `env.process(gen())`. |
| Resource types | `Resource` (FIFO slots), `PriorityResource` (lower number first), `PreemptiveResource` (priority plus preemption; the loser gets an `Interrupt` whose cause carries `by`, `usage_since`, `resource`), `Container` (numeric level), `Store`, `FilterStore`, `PriorityStore`. |
| Acquire | `with res.request() as req: yield req; ...` releases or cancels on exit, including during exceptions. Cancel manually retained pending requests when abandoning them. |
| Conditions | `a | b` (AnyOf) and `a & b` (AllOf) return a dict-like of event to value; test membership with the original event objects. AnyOf does not cancel the losers. |
| Interrupts | `proc.interrupt(cause)` throws `simpy.Interrupt` into the target; catch it around the interruptible yield, update remaining work, then resume or end. It does not cancel the target event. |
| Run boundary | After `env.run(until=event)` in 4.1.x the event can still show `processed == False`; do not use that as the only completion test. |
| Real time | `simpy.rt.RealtimeEnvironment(factor, strict)` is for timing tests only; develop logic on the plain `Environment`. |

## Bundled scripts

All scripts run a fixed finite-horizon exponential-arrival, exponential-service multi-server queue with a bounded waiting room, as a worked example and diagnostic harness. They reject URLs, symlinks, unknown JSON keys, NaN, oversized inputs and unbounded runs, never evaluate config text or import plugins, make no network calls, write outputs atomically with mode 0600 and refuse to overwrite without `--force`. Adapt the model for a real study; do not treat them as a general platform.

```bash
cd scripts
python3 validate_simulation_config.py queue.json                   # no simulation runs
python3 bounded_queue_scenario.py --config queue.json --output scenario.json \
  --trace-output trace.jsonl --trace-max-records 50000
python3 replication_runner.py --config experiment.json --output intervals.json
python3 event_trace_summary.py trace.jsonl                          # time-order check and summary (warns only on decreasing time)
python3 resource_monitor.py --help                                  # time-weighted resource monitor library and CSV summary
```

Reports use schema 1.2 and add `window_arrivals`, `window_rejected`, `window_departures`, `observed_completed`, `metric_windows` and `simpy_version`; the scripts refuse any SimPy version other than 4.1.2 because tracing depends on scheduler internals.

Queue schema (all optional, defaults shown):

```json
{"analysis_mode": "terminating", "base_seed": 20260723, "horizon": 480.0,
 "max_entities": 10000, "max_events": 200000, "mean_interarrival": 4.0,
 "mean_service": 6.0, "queue_capacity": 20, "servers": 2, "warm_up": 0.0}
```

Rules: `0 < horizon <= 1,000,000`; `1 <= servers <= 10,000`; `0 <= queue_capacity <= 100,000`; `max_entities <= 100,000`; `10 <= max_events <= 1,000,000`. `terminating` requires `warm_up` of 0; `steady_state` requires `0 < warm_up < horizon` (this checks consistency only, it does not prove steady state). An arrival that finds `servers + queue_capacity` entities in the system is rejected. Metrics exclude unfinished entities and report their count.

Replication schema: `{"confidence": 0.95, "model": {<queue schema>}, "replications": 20}` with 2 to 1,000 replications, `replications * max_events <= 5,000,000` and `replications * max_entities <= 2,000,000`. A metric undefined in any replication is reported as unavailable instead of dropping that run. A run that hits the event cap is a failed run, not a censored result: find out why before raising the cap.

Library use:

```python
from basic_simulation_template import QueueConfig, run_simulation
report = run_simulation(QueueConfig.from_mapping({"horizon": 120, "servers": 3}), replication=0)
```

## Pitfalls

- A single run presented as "the answer", or a CI built from customers in one run.
- Steady-state claims from a finite day, or a warm-up picked by eye from one noisy path.
- Unfinished entities silently counted as completed observations.
- Averaging queue samples by event instead of by time.
- Treating a same-timestamp priority or event-ID decrease in a processing trace as a scheduler bug; only decreasing time is an error.
- Zero-delay polling loops with only a time horizon as the stop rule.
- Shared global random state, so adding one random draw elsewhere changes every result.
- Treating a narrow interval around an unvalidated model as evidence about the real system.
