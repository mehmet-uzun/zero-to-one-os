# Measurement protocol

How to produce numbers that can carry a diagnosis: benchmark standards, execution modes, the validation matrix, comparison parity and the gate for live or costly probes.

## Contents

- Benchmark standards
- Execution modes
- Validation matrix
- Comparison parity
- Live and costly probes
- Statistics with perfstats.py

## Benchmark standards

- Measure the specific unit the report blames (one job, one endpoint, one source, one query), not an aggregate that hides which member is slow.
- Same input, same machine, same configuration for every run you compare. Record the environment block below with every result.
- Warm up before measuring: JIT compilation, import caches, connection pools and CPU caches distort the first runs. Discard the warm-up iterations explicitly and say how many.
- Report n, mean, p50, p95, p99 and standard deviation. Averages hide tail latency; never report only the mean.
- Run enough iterations for the decision you need (see execution modes). Compare before and after with the same benchmark and a statistical test (Welch's t-test); an improvement inside the run-to-run noise is not an improvement.
- Keep the machine quiet: no other heavy jobs, no debugger attached, power settings fixed. Note anything you could not control.

Environment block to record:

```
host: <CPU model, cores, RAM> | OS: <name version> | runtime: <language and version>
commit: <short sha> | config: <relevant flags, pool sizes, cache settings>
data: <input size, row counts, fixture name> | concurrency: <threads, workers, connections>
cache state: cold | warm | mixed | measured on: local | staging | live (approved)
```

## Execution modes

| Mode | Use for | Default |
|---|---|---|
| single-shot | Deterministic checks: a query plan, an allocation count, a config value | 1 run |
| repeat-N | Run-to-run sensitive behavior: caches, retries, concurrency, rate limits, GC timing | repeat-3 for a quick screen |
| warm-up + repeat-N | Latency and throughput where the first run is cold | warm-up + repeat-10 for a decision or a release-facing claim |

Costly cases start at repeat-3 and expand only when the answer is still unclear. If extra runs are expensive and the value is unclear, ask before expanding.

## Validation matrix

Write the matrix before running anything, then fill in what actually happened. Keep `question` unchanged after the run; put the observation in `observation_summary`.

| case_id | scenario | mode | question | setup | observation_summary | result_flag | evidence |
|---|---|---|---|---|---|---|---|
| K1 | Known-good control | warm-up + repeat-10 | Is the baseline release still fast on this machine? | previous release, same input | pending | pending | pending |
| S1 | Reported slow path | warm-up + repeat-10 | How slow is the named step now? | current commit, same input | pending | pending | pending |
| B1 | Larger input | repeat-3 | Does time grow linearly or worse with input size? | 10x input | pending | pending | pending |
| X1 | Concurrent load | repeat-3 | Does contention appear with 8 workers? | 8 parallel clients | pending | pending | pending |

`result_flag` values: `unexpected` (diverged from current understanding), `negative` (exposed a real problem), `expected` (matched, nothing new), `blocked` (no trustworthy observation). Add columns when they help: `variable_under_test`, `held_constant`, `control`, `repeats`, `warm_up`, `variance`, `risk_profile` (read-only, mutating, costly), `approval`.

Coverage categories to consider: known-good control (always, when a regression is suspected), the reported path, a boundary size, misconfiguration (pool size, timeout, index missing), transient external slowness, cleanup or retry behavior, concurrency.

A case is incomplete when the output omits the number you were testing, the script mixed several questions, hidden state (caches, earlier runs) was not controlled, or a regression question has no control. Narrow the probe and rerun; a small clean case beats a large ambiguous one.

## Comparison parity

For any before/after or A/B comparison, record before running:

- `variable_under_test`: the one thing that changes (commit, flag, index, pool size).
- `held_constant`: input, data size, concurrency, machine, warm-up count, repeat count, cache state.
- `output_constraint`: anything that keeps the work comparable (same result size, same page size).

If two runs differ in more than the variable under test, the comparison does not support a causal claim.

## Live and costly probes

Default to local and read-only probes. Before probing a live or shared service, a costly endpoint, or anything that reads environment variables, write a proposal and wait for the user's explicit approval:

- destination and why it is needed (a local reproduction could not answer the question);
- the exact command;
- environment variable names it reads (names only, never values);
- risk profile: read-only, mutating or costly, with the expected side effects and load;
- cleanup or rollback for mutating cases.

Approval covers that exact probe. Changing the command, the destination, the variables or the matrix needs a new approval. Never print secret values in logs or reports.

## Statistics with perfstats.py

`scripts/perfstats.py` uses only the Python standard library. Input files hold one number per line or numbers separated by spaces or commas; `#` starts a comment.

```bash
# One sample set, first 2 runs discarded as warm-up
python3 scripts/perfstats.py summary --warmup 2 before.txt

# Before/after: Welch's t-test, percent change of mean, p50 and p95, effect size
python3 scripts/perfstats.py compare --warmup 2 before.txt after.txt
python3 scripts/perfstats.py compare --higher-is-better before_rps.txt after_rps.txt

# Memory samples per iteration: growth per iteration, R^2, plateau check
python3 scripts/perfstats.py growth --warmup 10 --unit bytes heap.txt
```

Read the verdicts conservatively: `improved` needs p below alpha (default 0.05) and a change you would care about at the system's scale; `no significant difference` means the change did not beat the noise, so revert it. Fewer than 5 samples per side or fewer than 100 growth iterations produce a warning: treat them as a screen, not a decision.

Collecting samples:

```bash
# Wall time of one command, 12 runs, one number (seconds) per line
for i in $(seq 12); do
  /usr/bin/env python3 -c 'import subprocess,sys,time; t=time.perf_counter(); subprocess.run(sys.argv[1:], stdout=subprocess.DEVNULL, check=False); print(time.perf_counter()-t)' <command> <args>
done > "$TMPDIR/before.txt"
```

Replace `<command> <args>` with the step under test. For HTTP latency use the client's own timing (for example `curl -o /dev/null -s -w '%{time_total}\n' <local-url>`) against a local or approved target only.
