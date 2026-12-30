# Security model

Gates executes repository-described checks. Its safety boundary is explicit review and approval, not command sandboxing.

## `CHECK:` lines are code

`gate-check.mjs` runs each `CHECK:` through a shell with the checker's user permissions and inherited environment. A command can access files, network connections, credentials, and developer tools available to that process.

Before using an inherited ledger:

1. Run `node <skill-dir>/scripts/gate-check.mjs --status <gate-file>` to parse and display status without executing checks.
2. Read every `CHECK:`, `EXPECT:`, and `CWD:`. Inspect any script called by a check, including generated or ignored files.
3. Determine the shell from `--shell`, `GATES_SHELL`, or the platform default, and inspect the inherited `PATH`. For a new oracle with no exact approval, normal mode prints the resolved values without running it. Normal mode is not a universal dry run because an existing exact approval permits execution.
4. Run with `--approve` only when the complete resolved oracle is expected and understood.

Approval records live under `~/.gates/approved` by default. `GATES_APPROVAL_DIR` may select another directory only when it is a real, owner-private directory whose canonical target is outside the canonical repository root. The checker rejects symlinked stores and accepts a record only through a no-follow descriptor that still names the same owner-private, single-link regular file after reading. An approval is specific to the absolute ledger and gate, exact command and expectation, resolved working directory and shell, timeout, output and regex limits, regex startup/concurrency limits, platform, and full inherited `PATH`. A change to any bound input requires review and approval again. An approval is consent to execute; it is not evidence that the command matches the English gate title.

Approval does not snapshot files that a command invokes. If a referenced script, generated file, executable, fixture, or dependency changes while the approved command text remains the same, the old approval can still authorize the changed bytes. Inspect those dependencies again before running the command. Automatic ledger evidence carries a separate environment-independent digest of parsed `CHECK:`, `EXPECT:`, and raw `CWD:`; `--status` and the Stop hook reject stale or unbound definitions without executing, but neither revalidates artifacts. The digest is unkeyed and therefore detects definition drift rather than authenticating a result against a ledger editor. Run `--reverify` after dependency or input changes. When a workflow needs machine-enforced dependency currentness, put the expected dependency digests directly in approval-bound `CHECK:` text and validate them with a separately trusted tool or runtime. That remains user-designed coverage, not transitive tracing by gates.

Approval and lease locks fail closed instead of being stolen automatically. If an owning process terminates unexpectedly, verify the PID recorded in that specific lock is no longer running and that no operation can still own it before removing the abandoned lock manually. Do not bulk-delete lock directories while gates is active.

Do not run untrusted checks merely to learn what they do. Review them as source first. Use a disposable environment or stronger sandbox when source trust is uncertain.

## Shell and environment

Shell resolution follows `--shell`, then `GATES_SHELL`, then Node's platform default. The child inherits the current environment, including `PATH`. Changing the terminal used to launch gates can change which external tools resolve, especially on Windows.

Prefer repository-owned Node scripts and explicit `CWD:` values. A shell override does not install missing utilities, clean the environment, or restrict command access. The execution transcript shows the resolved `PATH`, capped for display. Persisted evidence includes resolved shell, working directory, exit status, a short `PATH` fingerprint, the match result, and a SHA-256/byte-count fingerprint of the exact canonical string supplied to `EXPECT:`. Both the raw stdout/stderr payload and that string's UTF-8 representation must fit the 1 MiB limit; invalid-byte replacement and the synthetic inter-stream newline count toward the latter, and an overflow is rejected before matching rather than truncated. Raw successful output is not echoed or written to the ledger. Failure diagnostics remain console-only, bounded, and stripped of terminal control, Unicode line-separator, and bidirectional-override characters. Gate-lint also caps each rendered field and the number of returned findings after escaping, while preserving full counts and exit semantics.

Regular-expression expectations run in at most four disposable workers. A separate five-second worker-startup limit applies before the 250ms match budget begins, so high `--jobs` concurrency cannot consume the backtracking budget merely by delaying worker startup. A timed-out worker is terminated and cannot certify a gate.

See [gates.md](gates.md) for the full shell and success contract.

## Scopes and leases are not a sandbox

Scopes limit gates's gate discovery, log target, hook association, dispatch waves, and lease labels. Ownership leases and dispatch launch barriers coordinate tools that voluntarily use the protocol. Neither mechanism prevents a process from reading or writing another path.

Separate worktrees can reduce ordinary path contention, but they may still share external caches and services. Use operating-system, container, or virtual-machine isolation for untrusted code. See [parallel-leases.md](parallel-leases.md).

## Stop hook and local state

Stop-time enforcement is not part of this skill. The optional `goal-loop-stop-hook` (guards package) reads ledgers without executing any `CHECK:` line and stays inert until the user starts a loop. Runtime, binding, dispatch and append-only audit files live under `.gates/` in scoped mode; legacy mode may use `.gates-hook-state.json`. Keep both in the project's ignore rules. Ledger, binding, lease, dispatch and state reads are bounded and require an unchanged regular single-link file; named invalid inputs fail closed instead of disappearing as an empty pipeline. Session ids in bindings and native agent ids in dispatch waves are routing values, not secrets or authentication tokens.

Each check runs beneath a detached Node supervisor that remains the process-group leader until the shell and every inherited stdout/stderr descriptor close. POSIX group cleanup is attempted only while that exact supervisor is still observed live. On Windows timeout cleanup, only the drive-root `taskkill.exe` under a consistent `SystemRoot` is accepted, never a `PATH` search. A successful signal request is not treated as proof of process exit, and the checker still settles on its own bounded timer.

## Evidence and logs

Command output can contain private paths or other sensitive text. Successful output is consumed only for matching and then represented by a digest and byte count; it is not copied into terminal success lines or gate evidence. Failure diagnostics are still visible in the local terminal, so checks must not emit secrets on either path. Dispatch state contains timestamps and opaque host handles. Never put prompts, credentials, or result bodies in a handle. Design checks to emit a concise success marker and avoid printing secrets. Review ledgers, dispatch state, and status logs before committing or sharing them.

A sealed wave proves only that the host returned a distinct native start handle for every declared leaf before Gates accepted a return. It does not prove exact CPU overlap, worker honesty, filesystem isolation, successful gates, or correct integration. `dispatch.json` is the transition authority; `status.log` is a later audit append. If that append is refused after a committed transition, the command succeeds with a bounded warning so callers inspect state instead of blindly replaying the transition.

Gates does not intentionally collect telemetry or send approval, gate, or hook-state records to a service. A `CHECK:` command can perform its own network or logging activity because it is arbitrary code.
