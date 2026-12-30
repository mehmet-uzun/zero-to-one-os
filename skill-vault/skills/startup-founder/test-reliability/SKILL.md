---
name: test-reliability
description: "A test fails intermittently, passes locally but fails in CI, or a new test touches ports, time, global state, subprocesses or concurrency (flaky, nondeterministic, isolation, race, order dependency). TR: kararsız test, ara ara kırılan test."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Test reliability

Write tests that stay correct under the real CI topology, not only alone on a quiet workstation, and diagnose existing flakes from evidence. This skill owns isolation and reliability decisions; it does not choose the project's test tiers or every command for a push.

## When to use
- Adding or changing a test that touches network listeners, ports, predictable paths, clocks, env, cwd, locale, subprocesses, threads, async teardown or shared databases.
- A test is intermittent, order dependent, or passes locally but fails in CI.
- Reviewing test isolation.

## When not to use
- The suite is red for deterministic reasons (use the test-failure-triage agent; it hands flakes back here).
- Browser/E2E selector healing, or a slow code path (use a profiling method).

## Steps (writing reliable tests)
1. **Model the topology.** Assume these layers can overlap unless the active config proves otherwise: tests inside one file; separate files or worker processes; independent runner processes in one job; different CI jobs sharing one host. Process isolation does not isolate host ports, predictable paths, external services, databases, sockets or inherited children. For every acquired resource name its owner, atomic allocation mechanism, readiness signal, registered cleanup and quiescence signal.
2. **Do not serialize the whole suite** for one unisolated fixture. Narrow the exclusive scope or change the allocation first; a serial block inside one runner cannot protect a host resource from another process or job.
3. **Allocate atomically.** Bind loopback with port 0 and read the assigned address only after the "listening" event; never scan for a free port and bind later. Use a private per-test temp root (`mkdtemp`, language equivalent), unique namespaces for databases, sockets, sessions and output locations, exclusive creation where a path must not exist. Keep stable recorded identifiers separate from ephemeral transport addresses and translate inside the fixture. Literal paths used only as parser input or expected values are not resources; leave them.
4. **Contain process-global state.** Treat env, cwd, fake timers, locale/timezone, module mocks, registries, console hooks, globals and global fetch interception as exclusive mutable resources. Prefer an injected dependency. When mutation is required: record whether the original was absent or present, restore that exact state, register restoration immediately, wrap the smallest scope in try/finally, keep an after-each fallback, and intercept only the exact call the fixture owns.
5. **Inject time.** When time is the subject, inject or fake the clock and always restore real timers. Use deterministic seeds for randomized input. Avoid wall clock, network and real filesystem in unit tests.
6. **Respect platform-owned semantics.** Windows and POSIX differ: file timestamps may not round-trip losslessly (read the expected value fresh instead of remembering it); env names are case-insensitive on Windows; file handles release asynchronously (bounded retry sized to measured contention); POSIX permissions and signals do not exist (explicit platform skip naming the reason, never an assertion weakened everywhere). Prefer an observation true on every platform.
7. **Budget timeouts against the lane.** A per-suite or per-case timeout overrides the runner default instead of yielding to it, so a smaller literal lowers what CI already granted. A tighter value carries its reason. Raise the hook (setup/teardown) budget together with the test budget. When a timeout is the subject, keep the outer wait far larger than the timeout under test.
8. **Synchronize on state, not sleep.** Wait for a readiness event, handshake, state transition, owned promise, latch, condition variable or observable condition. Use deferred promises or barriers to place a race at a deterministic point and prove the operations overlap. A timeout only bounds a wait; it is never what makes the assertion correct. Do not assert scheduler-dependent ordering unless ordering is the behavior. In UI tests use async matchers (`findBy*`, `waitFor`), never timer plus assertion, and create a shared client or cache once per test outside the render wrapper (a client created inside the wrapper resets on every render and flakes). An idle network does not mean the UI framework has rendered: wait for its render event or a visible post-condition, with the listener registered before the action and only the trigger wrapped (see flake-diagnosis 2b).
9. **Dispose to quiescence.** Register cleanup immediately after acquisition so assertion failures also release the resource. Stop new callbacks, detach listeners, restore hooks, terminate owned work and await the completion signal (child exit, server close, worker termination). Calling `abort`, `close` or `kill` without awaiting is incomplete teardown. When late completion is possible, prove disposal prevents it from touching another test.
10. **Prove the intended regression.** Watch an ordinary regression fail before the fix when practical; for a new guard, introduce the rejected case temporarily and see it fail. For a race, barriers prove overlap, repeated runs alone do not. For host resources run independent test processes concurrently. When a fixture spawns with its own deadline, assert no signal or timeout ended the child before asserting its exit status. Verify external state (files, logs, exits) instead of trusting the component's self-report. Stress runs supplement a deterministic regression, never replace it.

## Diagnosing an existing flake
Follow [references/flake-diagnosis.md](references/flake-diagnosis.md): clean tree, stress-repeat to measure the rate, reproduce under CI conditions (merge commit, seed, TZ, load, headless), freeze evidence, classify into one of nine classes (including reverse flakes, where a test passes only because content had not loaded), climb the smallest topology ladder, make the race deterministic with a barrier, fix at the owner, certify with 50 consecutive passes plus shuffled order. A diagnosis-only request stays read-only: report cause and evidence unless a fix is also requested.

## Reject flake-masking fixes
Not root-cause fixes: raising a timeout without naming the awaited state, adding retries, running the whole suite serially, swallowing errors or unhandled rejections, weakening assertions, normalizing away unstable behavior, adding a sleep, skipping the test. Two sanctioned exceptions: restoring a budget the lane already granted, or sizing a bounded retry to contention actually measured; and retries at a documented external-provider boundary.

**Quarantine** is only a temporary measure with an owner and an expiry date: a test failing more than 5 percent of runs without code change is flaky; move it to a non-blocking suite, open a ticket for the owning team, review the list weekly, remove retries and quarantine once the root cause is fixed. A quarantined test is not a pass and is reported as such.

## Verification
- Smallest focused regression for the affected behavior passes; add topology-specific evidence only when the change owns that risk: global mutation needs restoration evidence, subprocess or lifecycle work needs quiescent teardown evidence, ports/sockets/shared paths need concurrent independent-process evidence, a new guard needs a negative control.
- Before-and-after flake rate recorded (for example 3 of 20 before, 50 of 50 consecutive after) with exact commands and observed results. Never describe retries, skips or pending CI as passing.

## Pitfalls
- A passing local rerun proves nothing about an intermittent failure; one timeout does not prove a product race.
- Fixed temp names and hardcoded ports pass alone and collide in parallel.
- Cleanup placed after the assertion never runs on failure.
- Weakening a test to make it green hides the defect.
