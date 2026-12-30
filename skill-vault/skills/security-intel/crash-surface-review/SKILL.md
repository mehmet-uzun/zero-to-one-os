---
name: crash-surface-review
description: "Crash/halt-surface review of an always-on service: list reachable handlers with evidence, then one check per handler x crash class (panic, arithmetic, nil deref, bounds/type), falsified before reporting. General scan: security-scan. Türkçe: çökme yüzeyi incelemesi, servis çökertme, panic taraması."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Crash surface review

A handler-by-handler, crash-class-by-crash-class review of an always-on service's
externally reachable code, built to find the places where attacker-controlled input can
crash, halt, or hang the process. It differs from a general vulnerability scan by fixing
the inventory first (every reachable handler, with reachability evidence) and then running
a separate, falsified investigation per handler per crash class, instead of one pass
looking for "any bug".

## When to use

- The target is a long-running service where availability matters: a blockchain/consensus
  node, a daemon, a queue consumer, an always-on API or RPC server.
- You want a systematic pass over "can an external actor crash or halt this process", not
  a general code review.
- You have read access to the source and, ideally, its runtime configuration (what is
  actually wired into the running binary).

## When not to use

- A broad, multi-vulnerability-class scan of a repo, branch, PR or commit with a
  verification panel and patch option: use `security-scan`.
- Testing a live, already-running target you are authorized to test: use
  `authorized-dynamic-testing` (this skill is a static/source review).
- A single quick security pass over pending changes: the bundled `/security-review`.
- Dependency/CVE/supply-chain risk: `supply-chain-audit`.
- A design-level threat model before code exists: `threat-model`.

## Steps

### Phase 0 — Scope
1. Confirm with the user: which service/binary, which entrypoint protocols matter
   (HTTP, gRPC, RPC, WebSocket, queue/event consumer, peer/gossip protocol, consensus
   callback such as ABCI/BeginBlock-style hooks, CLI exposed over a network boundary).
   Record the commit/ref under review.
2. Gather what is needed to judge *production* reachability, not just source presence:
   startup/bootstrap code, dependency injection or module-registration wiring, build
   tags/feature flags, and any runtime configuration that gates a handler on or off.

### Phase 1 — Inventory of reachable handlers
3. List every distinct handler that an external actor can reach with their own input,
   through the protocols from step 1. For each: the exact file:line of the handler (or its
   registration), the external actor who can reach it, the input they control, and the
   concrete evidence that it is wired into the running binary (not a mock, test fixture,
   example, dead branch, or local-only tool).
4. Do not guess reachability. If registration can't be confirmed from code, configuration
   or build wiring, mark the handler `unconfirmed` and keep it out of the reviewed set
   rather than assuming either way.
5. Deduplicate: merge handlers that are literally the same code path, but never merge
   handlers whose validation, authorization or crash exposure actually differs.

### Phase 2 — Per-handler, per-class investigation
6. For each confirmed handler, open one investigation per crash class below. Keep each
   investigation scoped to that one handler's reachable code (its body and the
   production-reachable callees it invokes), not the whole repository:
   - **Explicit panic/abort/unhandled exception** — direct panic/abort/raise calls,
     "must"-style helpers that panic on error, assertion/require helpers, or library calls
     documented to panic/throw on malformed input or state.
   - **Arithmetic** — integer division or modulo by an attacker-influenceable divisor,
     overflow/underflow in an unchecked path, invalid operations on big-number/decimal
     types, conversions followed by an unsafe operation.
   - **Nil/null/undefined dereference** — dereferencing a pointer, interface, optional, or
     map/lookup result that can be nil/null when the expected invariant (construction-time
     wiring, prior validation, non-empty collection) doesn't actually hold on this path.
   - **Bounds and type** — out-of-range index or slice, assumptions about non-empty
     collections, unsafe casts, single-value type assertions, reflection on attacker-shaped
     data, decode results consumed without a length/type check.
7. For every candidate, write down: the exact guard(s) that are supposed to prevent it,
   what each guard actually proves (not what its name suggests), and the attacker-controlled
   path that could still violate the assumption — reordering, replay, stale/cached state,
   partial updates, empty-after-filter results, type confusion between "not found" and
   "zero value", or a configuration path that disables the guard.

### Phase 3 — Falsification before reporting
8. Before accepting any candidate as a finding, actively try to disprove it: re-read the
   cited lines, rebuild the end-to-end trigger path from the external actor's input to the
   crash site, and look for an earlier validation, type system guarantee, or
   recover/catch that blocks it. A candidate you cannot disprove *and* cannot fully prove
   stays `unconfirmed`, with the blocker stated — never promoted to a finding on a hunch.
9. Exclude: tests, mocks, examples, benchmarks, dead code, developer-only tools, anything
   gated to a trusted local host/process, and anything that needs an unsupported
   configuration to reach.

### Phase 4 — Output
10. For each confirmed finding, report: handler file:line, crash class, the external actor
   and the exact input/sequence that triggers it (a concrete example, not a vague
   description), the ordered trigger path (hop by hop with file:line), the guard that
   should have stopped it and why it doesn't, and severity in terms of impact (crash vs.
   hang vs. resource exhaustion) and reach (any external actor vs. a privileged one).
   Hand confirmed findings to `vuln-report-writer` for a structured write-up, or to
   `finding-poc-builder` to turn one into a reproducing test in your own authorized
   codebase.

## Verification

- Every reported finding traces to a concrete file:line the user can open and confirm, with
  an explicit external actor and input — no "might be exploitable" without a path.
- Every excluded candidate is excluded with a stated reason (test-only, unreachable,
  guarded, unsupported config), not silently dropped.
- Nothing in this skill submits input to a running system, writes to the reviewed
  repository, or executes code; it is a read-only source review.

## Pitfalls

- Treating source presence as proof of reachability — always trace to startup/registration
  wiring, or mark `unconfirmed`.
- Re-investigating the same guard failure as a "new" finding for every handler that shares
  it; note the shared root cause once and list the affected handlers.
- Letting "it looks suspicious" stand in for a disproven-or-confirmed verdict — Phase 3 is
  mandatory for every candidate, not optional for the obvious-looking ones.
- Scope creep into unrelated style or correctness issues that have no crash/halt
  consequence; this skill is about availability, not general code quality.

## References

Pattern generalized from a chain-halt review methodology for always-on consensus
services; crash classes and the falsification-before-reporting discipline apply to any
long-running server, not only blockchain nodes.
