# Flake diagnosis

Use when investigating an existing probabilistic test or CI failure. Keep the requested read/write scope: diagnosis does not authorize a fix, a workflow rerun or a CI configuration change.

## 0. Start clean and measure the rate
1. Do not run repeated tests on a dirty tree:
   `test -z "$(git status --porcelain)" || { echo "dirty tree: commit or stash first"; exit 1; }`
2. Detect the framework from project config. Run the target 20 times without stopping at the first failure so the real ratio is known:
   ```bash
   passes=0; fails=0
   for i in $(seq 1 20); do
     if <test-command>; then passes=$((passes+1)); else fails=$((fails+1)); fi
   done
   echo "$passes passed, $fails failed out of 20"
   ```
   Examples of `<test-command>`: `npx vitest run <path>`, `npx jest <path> --runInBand`, `pytest <path> -v`, `cargo test <name> -- --nocapture`. Go has a built-in: `go test -count=20 -run <TestName> <pkg>` (add `-race` for the race detector). C++ with sanitizers: rebuild with address, undefined-behavior and thread sanitizers and rerun.
3. Keep stdout and stderr of failed iterations.
4. If the target fails every time locally, the rate is unknown: rerun a few times and make sure the failure is not a setup problem (stale build, missing migration, unstarted dependency) before calling it a real failure or a flake. Passes alone but fails with its group means order dependence.

### Reproduce under CI conditions
Make the local run match the failing job, one difference at a time, cheapest first:
- Same code: for a pull request job, CI often tests a temporary merge of the PR head into the target branch. Read the checkout step of the log for the two commit ids, check out the target commit detached and merge the PR commit.
- Same files and seed: reuse the exact file group and the random-order seed printed in the log; parallel runners split files differently on every run.
- Same environment: `TZ=UTC`, the CI locale, eager loading or production-like boot where CI uses it, no local override files or custom config, the same log level, a fresh test database in the CI schema state, no preloader or watch daemon, precompiled assets instead of a dev proxy, the same browser and driver versions, and the same server thread count.
- Same mode: headless against headful for browser tests; try both.
- Same load: CI runs one worker per CPU, each with its own browser and database. Run a CPU stress tool beside the test to slow it down; do not lower production timeouts.
- Tools that give seed, commit and rerun commands from a failed CI URL are worth using when the project has them.
- Time-of-day correlation (failures cluster in evenings or weekends) is a lead, not proof of a clock bug. Separate setup failures from real test failures and look for recurring test names first.

## 1. Freeze the evidence
Record repository, workflow, job, commit SHA, runner labels, timestamps, the exact failing test or command and the first stable failure signature. Keep infrastructure messages apart from test output. Compare several failing and passing runs, preferably of the same SHA; otherwise verify the test and CI config are identical across the compared commits. Use CI logs and metadata to see whether failures overlap on one host or resource namespace. Link supporting runs instead of pasting large logs.

## 2. Classify (from recorded evidence, not from the eventual fix)
- **Host-resource collision:** same port, socket, database, predictable path, cache or external namespace acquired by independent processes or jobs (`EADDRINUSE`, lock errors, deadlocks).
- **Incomplete lifecycle:** teardown returns before children, workers, streams, servers or callbacks are quiet; later output or mutation appears in another test.
- **Process-global contamination:** outcome depends on order or leaked env, cwd, fake timers, globals, mocks, locale, singletons. Symptom: passes alone, fails in the full run. Check with the framework's shuffle (`--sequence.shuffle.tests` for Vitest; for pytest detect a plugin first with `pytest --help | grep -- '--random-order'` or `--randomly-seed`, and record shuffling as unavailable if none is installed; never pass a flag the plugin does not advertise).
- **Load-sensitive synchronization:** a sleep, polling interval or assumed event-loop turn stands in for readiness. Symptom: fails on loaded CI, passes on a fast machine.
- **Clock and timezone skew:** fails around midnight UTC, month or year rollover, different locale.
- **Platform or entry-path mismatch:** failure follows an OS, shell, filesystem rule, source versus build mode or executable entry (timestamp precision, env name case, handle release, permissions). A pass on one OS says nothing about another lane.
- **Product concurrency defect:** the test controls its resources, reproduces deterministically with explicit overlap, and exposes a race in shipped behavior.
- **External-provider transience:** a live API or network boundary matching its documented retry policy.
- **Runner infrastructure:** checkout, download, disk or runner service failing independently of the test command. Require direct runner evidence; where a pool exposes no host metrics, say so and classify from the logs (one signature repeating across unrelated branches on one pool suggests shared-host contention).
- **Reverse flake (false pass):** a test that passes only sometimes although the code state should always fail it. Typical case: an absence assertion ("the banner is not shown") passes because the element has not loaded yet, and fails when it loads in time. Check what the assertion would see on a settled page; if the settled result differs, the intermittent pass is the bug. Fix by waiting for the loaded state first, then asserting.

Report each independent fact separately; do not collapse a timeout, signal, exit code and assertion into one inferred outcome.

## 2b. Waiting for framework rendering, not just the network
In UI tests an idle network is not a rendered page: the response arrives, then the framework applies it on a later turn (a partial-update stream, a navigation, a frame load, a change-detection pass). An assertion between those two moments reads stale content.
- Wait for the framework's own render event or a visible post-condition (spinner gone, success toast, expected element present), chosen by what the server action returns: partial update, redirect, or frame update.
- Register the event listener before triggering the action, and wrap only the trigger in the wait; never wrap the assertion.
- A trigger that itself starts an asynchronous reload must finish before the next interaction: clicking a menu while a background reload is about to repaint it is a classic flake.
- Prefer assertions that re-query the DOM on each retry; a stale node reference to a container the framework replaced never recovers.
- Multiple toasts or dialogs in sequence: dismiss by message, not "the first one".
- Reading expected values from an unreliable source (an element still being updated) is the same class; read from the stable source.

## 3. Reproduce the smallest topology
Start with the owning file or test name; raise concurrency only to the first rung that reproduces the signature:
1. one test process; 2. concurrent tests or files; 3. several independent runner processes; 4. the owning repository gate with its configured worker count; 5. separate jobs sharing the implicated host resource.

Match the active config, env, source/build mode and platform. Do not lower a production timeout or add random load to manufacture a different failure. If the signature belongs to a platform you cannot run, stop at the last reachable rung, record that limit, and use CI as the reproduction, changing one suspected owner per run. For a suspected race, replace probabilistic timing with a barrier at the contested transition. For a suspected host collision, prove simultaneous acquisition of the same identifier, or prove that atomic unique allocation removes the conflict.

## 4. Fix at the owner (only when authorized)
Fix the component that allocates, publishes readiness, mutates global state or owns teardown. Not in a snapshot normalizer, retry wrapper, wider timeout, global serialization or weaker assertion. Patterns: condition-based waiting instead of `sleep`; `vi.restoreAllMocks()` / real timers / data cleanup in after-each; port 0 and per-test temp dirs.

## 5. Certify and close
1. The fix fails under a negative control or the pre-fix state and passes under the same topology afterward.
2. 50 consecutive passes, stopping on any failure:
   ```bash
   for i in $(seq 1 50); do <test-command> || { echo "failed on iteration $i"; exit 1; }; done
   echo "50/50 consecutive passes"
   ```
3. The enclosing file passes with shuffled order where the framework supports it.
4. The full project suite shows no regression. A quick last check after a fix: run the repaired test about ten times and confirm it fails less often than before (the 50 pass run above is the certificate).
5. Any concurrent-process, restoration or quiescent-teardown proof required by the resource owner passes; remaining CI checks are reported as passing, pending, skipped or failing from their observed state.
6. If it cannot be fixed, disable it with a skip reason carrying the date, the ticket id and what is known, and assign an owner; link the failing run and the exact test location in the ticket. In the fix commit or ticket name the test, the failing run and the interpretation of the cause, so the next person can try something else if it recurs.
7. Report: flake rate before, supported classification with evidence links, remediation, verification result. Do not run until a test happens to pass and call that stable; stop when the evidence establishes the conclusion, or report the missing fact that blocks it.
