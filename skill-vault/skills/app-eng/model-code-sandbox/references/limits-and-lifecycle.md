# Limits and lifecycle

## Limits to set on every session

| Limit | Bounds | Notes |
|---|---|---|
| Heap bytes | memory the sandbox allocates | counts requested allocations, not process RSS; leave headroom and add an OS or cgroup limit on the process itself |
| Execution time per run | CPU time while the interpreter executes | usually excludes time waiting on host calls; not wall clock |
| Execution time per host round trip | one uninterrupted stretch of code between two host calls | resets at every host answer |
| Recursion depth | nested call frames | a caught recursion error is recoverable; native-stack callbacks are capped separately and lower |
| Host round trips (suspensions) | external calls, lookups, sleeps | stops retry loops while time budgets are paused; the abort is clean and the session stays consistent |
| Total sleep | cumulative waiting on sleep calls | charged before waiting |

Pre-check size-predictable operations before allocating (large repeats, big integer powers and shifts, large `replace`, wide formatting) so a one-line memory bomb fails immediately instead of after the machine is out of memory.

## Backstops outside the sandbox

The in-sandbox time check runs at interpreter checkpoints, so code that wedges the interpreter itself escapes it. Add:

1. A hard per-call deadline in the host that kills the worker and surfaces a crash error with a timed-out flag. A loop of quick host calls resets it, so it alone does not bound the whole call.
2. A grace-period kill for each duration limit you set: if the sandbox does not raise its own timeout within the grace, the worker dies.
3. A cumulative budget you count: sum execution time reported per turn across the whole session and end the session when it passes your cap. Per-run limits restart on every run.
4. A cap on collected output (print or log capture) in the host; it is separate from the sandbox heap.

Always set a hard deadline and at least one in-sandbox duration limit for untrusted code that may suspend repeatedly.

## What is not covered by typical limits

- Compile or parse time before the VM starts (nesting depth is capped structurally; isolate compilation in the worker, not the host).
- Memory held by the host for wrappers of objects sent into the session (grows until the session ends).
- Mount memory (each mount has its own cap).
- Protocol decoding of worker messages (needs its own allocation budget).
- Entropy requests served by your callback (cap them yourself).

## After a limit fires

| Trip | Session state | Action |
|---|---|---|
| Heap or time limit | terminal; no guarantee about heap or reference counts; a later run may silently succeed on a corrupt heap | discard the session, tell the model what happened in one line, start fresh |
| Worker crash or hard kill | session lost | start fresh, log the snippet for the corpus |
| Round-trip cap | uncatchable abort, clean | session usable until the next suspension; usually end it anyway |
| Recursion error | catchable inside the code | continue |

The pool usually does not close the session for you; ending it is your job.

## Time and entropy as capabilities

Wall-clock reads let code measure elapsed time. Freeze the clock to a fixed instant when determinism matters (it also pins monotonic and performance counters), set the time zone explicitly, seed the random generator for reproducible runs, and cap entropy requests.

## Snapshots

Two kinds of serialised state:

| | Taken | Restored | Contains |
|---|---|---|---|
| Session dump | between runs | into a fresh session, then keep running | globals, functions, classes, consumed time budget |
| Suspension snapshot | mid-run at a host call | into a fresh session, then resume | all of the above plus the paused call stack |

Use cases: approval gates (store at the sensitive call, resume on approval), long tool calls, surviving restarts, forking one state into several sessions.

Trust and lifecycle rules:

- Only restore bytes your own host produced. Verify an HMAC or signature (key kept outside the sandbox and the storage) before loading; a checksum delivered with the bytes is not authentication.
- A dump is state plus a request that can ask for host callbacks: loading an invalid or tampered one has no correctness or availability guarantee.
- Load only into a fresh session, before any run; a failed load discards the worker.
- Travels with the dump: its own limits and configuration, the consumed time budget, the suspension cap (the count resets). Does not travel: mounts (pass the same ones again), host-object registrations (they come back as read-only proxies and calls on them fail), overlay writes, tracing context, pending futures.
- A dump taken while a host call is being answered re-announces that call on restore. Idempotency keys make this safe.
- Dumps carry a format version. After an upgrade that changes meaning, an old dump is refused and the session must be rebuilt by replaying its runs. Keep the run log so you can.
- Only one suspension is live per session; to branch, dump and restore into separate sessions.
- Cap dump size (hundreds of MB is a sign something is wrong).

## Type-check retry loop

1. Declare host-function signatures once as stubs.
2. Put the same stubs in the model prompt and in the checker.
3. Run the checker before execution; a failing snippet never runs and never enters the accumulated context.
4. Hand diagnostics back verbatim (rule name, line, underline) with the script name set to something meaningful.
5. Cap retries; after the cap, report the failure instead of looping.
6. Skip the checker per run only on purpose (for example generated glue you control).
