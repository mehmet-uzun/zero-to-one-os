# Slow test suites and runner memory

Use when the operation being optimized is a test run. The goal is a real reduction in suite time or memory with coverage intact, not runner tuning by guesswork.

## 1. Baseline before any change

- Full-suite ranking first: use the runner's per-file or per-group duration report (JSON reporter, `--durations`, or a shard summary) and rank files by time and memory.
- Then scope: run the smallest relevant subset with one worker, verbose output, and a resource report, for example:

```bash
timeout 240 /usr/bin/time -l <test command> <file> --maxWorkers=1 --reporter=verbose   # macOS
timeout 240 /usr/bin/time -v <test command> <file> --maxWorkers=1 --reporter=verbose   # Linux
```

- If you suspect import cost, enable the runner's import-duration breakdown if it has one (for example Vitest's import duration reporting) or profile module load time directly (Python: `python -X importtime`; Node: `--cpu-prof` on the test entry). Per-test duration lists (`pytest --durations=20`) show body time only.
- Re-run single files when grouped or full-suite numbers look stale or noisy. If a grouped run reports a lane failure but the per-test JSON says all passed, record it as harness noise and verify the suspect file directly.
- Parallel runs that share a module cache directory need distinct cache paths, or the numbers contaminate each other.

## 2. Separate the metrics

Measure with the same command, per file or shard:

| Metric | Answers | Source |
|---|---|---|
| Wall time | User-visible suite cost | `time` wrapper, CI job time |
| Test body time | Cost of the assertions themselves | Runner per-test output |
| Import or setup time | Broad barrel files or heavy fixtures | Runner import breakdown, `importtime` |
| CPU user versus sys | CPU-bound or wait-bound | `/usr/bin/time` |
| Max RSS | Memory pressure, OOM risk | `/usr/bin/time` |
| Heap evidence | Real leak versus retained module graph | Heap snapshots, retainers |

Compare runner duration, test body, import breakdown, wall time and max RSS together: the file that looks slow by wall time may be slow only in imports.

## 3. Pick the next attack by return and risk

- High return: one file or test dominates seconds or RSS and has a clear root.
- High leverage: one shared barrel or helper causes every run to load a broad runtime.
- Lower risk: static descriptors, parsing, routing, auth bypass, setup hints, registry fixtures, test server lifecycle.
- Higher risk: real memory or runtime behavior, live providers, protocol contracts, broad production refactors.

## 4. Common root causes

- A full runtime or plugin loaded just to read static data.
- Broad barrel or index modules pulled into hot tests; package root aliases that pull focused subpaths back into the broad graph.
- Partial-real mocks that import the actual broad module (`importActual`-style) around it.
- Module cache reset plus fresh imports inside per-test loops.
- A registry seeded once in a before-all hook while runtime state is reset after each test.
- Per-test server, gateway or client start-up when a state reset would do.
- Idle snapshots or fixtures paying for default model, auth or config resolution.
- Discovery work triggered before checking whether the arguments need it.

## 5. Fix the root cause, not the symptom

- Move static metadata and parsing into narrow helpers or lightweight artifacts reused by the full runtime and the fast path; keep heavy loads behind explicit execution boundaries.
- Prefer dependency injection, explicit fixtures and pure helpers over broad mocks.
- Reuse suite-level servers and clients when a fresh handshake is irrelevant to the test.
- Keep schedulers and background loops off unless the test is about scheduling.

## 6. Preserve coverage shape

- Do not delete a slow integration proof unless the exact production composition is extracted into a named helper and that helper is tested.
- Keep one cheap integration smoke test where cross-component wiring matters.
- State explicitly what incidental coverage was removed, if any.

## 7. Memory: leak or retained graph

Do not call RSS growth a leak without snapshots or retainer evidence. Classify the finding as one of: real leak, retained module graph, inconclusive. Escalate to heap analysis when RSS keeps growing across intervals, workers run out of memory, or app objects are retained.

## 8. Re-benchmark and report

Re-run the same command after the change and compute seconds and percent gain. Report:

| Metric | Before | After | Gain |
|---|---:|---:|---:|
| File wall time | Xs | Ys | -Zs (P%) |
| Max RSS | X MB | Y MB | -Z MB (P%) |
| CPU user/sys | X/Y s | A/B s | explain |

Handoff lines: root cause, suite scope, files changed, before/after numbers (wall, runner or import, CPU, RSS), leak classification if memory was involved, coverage retained, verification commands.
