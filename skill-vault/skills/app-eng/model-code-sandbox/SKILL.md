---
name: model-code-sandbox
description: "Design how an app runs code a model wrote: sandbox choice, no ambient authority, host-function validation, resource limits, type-check retry, pause and resume. Model yazımı kod çalıştırma, code mode, sandbox seçimi, kod yürütme limitleri."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Model code sandbox

Design the execution layer for an application whose model writes code (a "code mode" or REPL tool) that nobody reviews before it runs: pick the isolation tier, decide what the code may reach, bound its resources, and give the model useful failures to retry on.

## When to use

- Adding a tool where the model writes a script that calls your tools, filters big data before it enters context, or loops over results instead of one tool call per turn.
- Choosing between an in-process interpreter, a container, WASM, a microVM or a hosted sandbox service for model-written code.
- Reviewing a host function, tool bridge or file mount that sandboxed code can call.
- Setting memory, time, recursion and call-count limits, or deciding what happens after a limit fires.
- Pausing sandboxed code at a tool call (approval gate, long job, restart) and resuming it later.

## When not to use

- Configuring the Claude Code Bash sandbox for your own agent session: `sandbox-configuration`.
- Rendering untrusted HTML or archives in a headless browser: `untrusted-render-sandbox`.
- Ordinary tool calling, structured output, streaming and agent scaffolds without model-written code: `llm-api-integration`.
- Measuring whether code mode beats plain tool calling: `llm-eval-harness`.
- Reviewing an existing app end to end: `llm-app-reviewer`.
- Running code you or a teammate wrote and reviewed: use the normal runtime.

## Steps

1. **Decide whether code mode earns its risk.** Plain tool calling is enough when each turn needs one or two independent calls. Code mode pays off when the model must compose many calls, loop, branch on results, or reduce large tool output before it reaches context. Write the reason down; every capability you add below is attack surface.
2. **State the threat model.** The code is unreviewed. The model is not adversarial by assumption, but anything it read (a web page, a tool result, a document) can steer it. Assets to protect: host files, environment secrets, network reach, other users' sessions, host CPU and memory, and every host tool you expose.
3. **Pick the isolation tier** with the table below (details and trade-offs in `references/sandbox-matrix.md`). Default to the lightest tier that gives the language support you need, and add OS-level isolation underneath whenever the code can run on a host that holds anything of value. Never `exec()` or `eval()` model code in the application process.

   | Tier | Language support | Isolation | Pick when |
   |---|---|---|---|
   | Language-level interpreter (restricted subset, no I/O in the VM) | partial | strong for what it implements; not OS-level | many short snippets, tool orchestration, low latency, pause and resume needed |
   | Container, one per session or per run | full | kernel namespaces and cgroups; escapes exist | full ecosystem, libraries, files; startup in the hundreds of ms is fine |
   | WASM/WASI runtime | almost full | capability model, preopened dirs only | no daemon wanted, pure-Python or WASI-built packages enough |
   | MicroVM or hosted sandbox service | full | strongest; code and inputs leave your network when hosted | untrusted multi-tenant code, full ecosystem, you accept latency and a vendor dependency |
   | Browser-oriented WASM runtime on the server | full | not designed for server isolation | avoid for server-side untrusted code |
   | Bare `exec()` or subprocess with app privileges | full | none | never for model code |

4. **Grant capabilities explicitly.** Start with nothing: no files, no environment variables, no network, no process spawning, no clock beyond what the task needs. Add one mount or one host function at a time, each read-only unless writing is the point. Run workers with an empty environment so secrets are never in their memory. Treat everything coming back from a worker as untrusted input and discard a worker that breaks protocol. Pin the worker binary by absolute path instead of letting `PATH` choose.
5. **Treat every host function as host authority.** It runs in your process with your privileges. Follow `references/host-function-checklist.md`: narrow verbs (`get_invoice(id)`, not `read_file(path)`), validate every argument as untrusted input, prefer a canonicalizing mount over a hand-written file reader, allow-list methods and attributes of host objects (default none), return only plain data types, and make callbacks idempotent. Use `templates/host_function_guard.py` as the starting point.
6. **Set resource limits before the first run** (table in `references/limits-and-lifecycle.md`): heap bytes, execution time per run, recursion depth, number of host round trips, total sleep. Add two host-side backstops that do not depend on the sandbox cooperating: a hard per-call deadline that kills the worker, and a cap on the session's cumulative cost that you count yourself, because in-sandbox budgets restart on every run.
7. **Know what a limit trip means.** A memory or time limit stops the code mid-operation and leaves no guarantee about the heap. End the session and start a fresh one; do not feed it again. A caught recursion error and a clean call-count abort are the exceptions, and the session stays usable. Never reuse state from a tripped session for the next model turn.
8. **Check code before running it.** If the sandbox runs a language subset, validate with a type checker or linter that knows exactly that subset and your host-function stubs. Give the model the same stubs in its prompt that the checker enforces. Return the diagnostics as a retry prompt (file name and line as the model wrote them) and cap retries at two or three. Passing the check does not prove the code runs: dynamic compilation (`eval`, `exec`) and unsupported syntax slip through, so keep the runtime error path too.
9. **Report failures usefully and safely.** Return the exception type, message and the line from the model's own snippet. Do not return host tracebacks, host paths, environment values or library internals.
10. **Add pause and resume only if you need it.** Useful for approval gates on sensitive calls, long tool calls, process restarts and forking one state into several branches. Rules: verify a MAC or signature on a stored snapshot before loading it (a checksum next to the bytes is not authentication), load only into a fresh session, expect limits and the consumed time budget to travel with the dump while mounts and host-object registrations do not, and expect a call that was in flight to run again after restore. Details in `references/limits-and-lifecycle.md`.
11. **Regression-test the boundary** with a hostile corpus: infinite loops, memory bombs, deep recursion, huge string repeats, sleep loops, retry loops on rejected host calls, reads outside the mounts, environment and network probes, imports of unavailable modules. Run it with `scripts/run_corpus.py` (stdlib, runs the command you give it, one snippet per child) and count outcomes by status. A crash of the worker is a finding even if the host survived.

## Verification

- Every capability the code can reach is listed once, with its owner and its argument validation. No capability exists that is not on the list.
- `python3 scripts/run_corpus.py --selftest` passes, and your sandbox command run over `templates/hostile-corpus.jsonl` shows zero `FAIL` rows (a `crash` always fails); any `backstop` (WARN) row means an in-sandbox limit did not fire and only the host deadline saved you.
- A secret placed in the host environment is not readable from sandboxed code (probe `os.environ`-style access with a canary value).
- After a forced limit trip, the next model turn starts in a new session (assert the session id changes).
- A snapshot with one flipped byte is rejected before load.

## Pitfalls

- A language-level sandbox is not an OS sandbox. A bug in the interpreter can reach the host; the worker process and its OS privileges decide the blast radius. Combine it with a container or a low-privilege user for anything multi-tenant.
- Slow host functions are free in execution-time budgets that pause while the code waits on the host. Bound the whole call with a wall-clock deadline too.
- A loop of quick host calls resets per-turn timers; count round trips.
- Per-run limits restart on each run, so a session fed repeatedly is bounded only by what you count.
- Exposing `read_file(path)`, `fetch(url)`, `run_sql(text)` or `sh(cmd)` as a host function hands the model a filesystem, network, database or shell. Wrap each as a narrow, validated verb.
- Do not run model code through a shell (`shell=True`, `sh -c`): pass an argument list and keep model text out of the command line.
- Latency and size numbers in vendor docs come from one machine and one run; use them for order of magnitude and measure your own.
- Restoring a snapshot across a restart re-announces the in-flight call: a non-idempotent callback (send email, charge) runs twice.
- Sending sandbox transcripts (code, tool results) to a hosted service or a logging vendor exports whatever the code touched.

## Requirements

None required. Optional: a restricted-subset interpreter library or a container runtime, depending on the tier chosen. A hosted sandbox service is a paid third-party dependency; prefer a local tier first. Support scripts use Python 3.9+ stdlib only.

## References

- `references/sandbox-matrix.md`: tier comparison, what each isolates, latency orders of magnitude, how to measure.
- `references/host-function-checklist.md`: argument validation, narrow tool surface, mounts, host objects, idempotency.
- `references/limits-and-lifecycle.md`: limit table, backstops, terminal errors, snapshots and trust.
- `scripts/run_corpus.py` and `templates/hostile-corpus.jsonl`: boundary regression runner and probe corpus.
- `templates/host_function_guard.py`: validated host-function wrapper pattern.
