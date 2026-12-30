# Sandbox tier comparison

Use this when choosing where model-written code runs. Rows are tiers, not products. Numbers are order-of-magnitude figures from one vendor's single-machine benchmark (laptop-class CPU, one sample per sandbox); re-measure on your hardware before relying on them.

| Tier | Language completeness | Isolation | New sandbox | Escape reaches | Setup | File access | Pause and resume |
|---|---|---|---|---|---|---|---|
| Language-level interpreter, pooled worker processes | partial subset, few stdlib modules, no third-party libs | strict at language level, no OS-level layer | about 1 ms from a warm pool, a few ms for a new pool | the worker process with the app's OS privileges | package install, a few MB | mounts with canonical paths | interpreter state in kilobytes |
| Same interpreter behind a network service plus OS isolation | same subset (or full via proxy to a full runtime) | language-level plus container or VM | a few ms, plus network round trip | an empty container | run an image, one signing key | client mounts over the wire | as above, server hands out a signed dump when draining |
| Container (local daemon) | full, any library | namespaces, cgroups, network policy | about 200 ms | the daemon host; container escapes exist | daemon, images, orchestration | bind mounts, volumes | no (experimental checkpoint tools only) |
| WASM/WASI runtime in process | almost full; C-extension packages need a WASI build; no sockets, no subprocess, no threads | WASM sandbox plus capability model | tens of ms when precompiled, hundreds when compiled at start | the application process (embedding bugs) | runtime package plus a build of the language, tens of MB | preopened directories only | no |
| Hosted sandbox service or microVM | full | microVM or container, operated by a provider | about 1 s or more | a machine in the provider fleet; code and inputs leave your network | API integration, tokens, a network dependency | upload and download through an API | whole-memory image, hundreds of MB, tied to host CPU and kernel |
| Browser-oriented WASM runtime on a server | full | built for browsers; the host JS runtime may be reachable | seconds, mostly loading the runtime | the JS runtime on the app host | large runtime download, async init | virtual filesystem | no |
| Bare `exec()` or a plain subprocess | full | none: filesystem, network, environment, commands all reachable | under 1 ms in process, tens of ms for a subprocess | the application | none | direct | no |

## Reading the table

- **Local versus remote.** A local tier runs on the application host: an escape reaches that host and capacity is that host's memory and CPU. A remote tier runs elsewhere: an escape reaches those machines, every command costs a network round trip, and capacity scales by adding machines. A container daemon on your app host is local; the same daemon on a cluster is a sandbox service you operate.
- **Snapshotting** means pausing code mid-execution, serialising its state and resuming it, possibly elsewhere or more than once. Only an interpreter built for it can do that cheaply and know what the code was waiting for. A microVM saves its whole memory without knowing what the code awaited. Workflow-replay frameworks replay code written for them and do not apply to a script a model just wrote.
- **Full language versus subset.** A subset interpreter runs only what the model's code stays inside. If the model imports a module the subset lacks, the run fails, so pair it with a checker that knows the subset (see SKILL.md step 8) or choose a tier with full language support.
- **Agent-run cost.** A REPL needs state across commands. A tier without a persistent interpreter (containers, one-shot WASI commands, per-call services) replays commands 1 to n on command n or keeps a long-lived process you manage. Count that replay when comparing latency.

## Choosing

1. Need third-party libraries, native extensions or arbitrary files: container, WASM with a suitable build, or a sandbox service. Add a low-privilege user, read-only root filesystem, no network by default and cgroup limits.
2. Need many short orchestration snippets with tools, low latency and approval gates: language-level interpreter, with the worker under a low-privilege user or container.
3. Untrusted tenants or hostile inputs: add OS-level or VM isolation regardless of the tier above it.
4. Policy forbids code or data leaving your network: local tiers only.
5. Never choose a tier by its speed alone; choose it by what an escape reaches.

## Measuring your own

Time two things separately: getting a clean sandbox for a new session (include pool creation once per process, not per session) and ten sequential commands in an existing one. Take a median over at least 20 runs with an idle gap between runs as an agent would have while waiting on its model; caches go cold. Record hardware, runtime versions and date next to the numbers.
