---
name: rust-unsafe-ub-audit
description: "Rust unsafe/UB audit, Miri first: find unsafe, run escalating Miri flags, classify against a 14-class UB taxonomy, fix with proof, SAFETY comment standard. TR: Rust unsafe denetimi, undefined behavior avı, miri taraması, soundness kontrolü."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Rust unsafe and UB audit

Find, classify, fix and prove undefined behavior (UB) in Rust `unsafe` code. Miri (the MIR interpreter) is the main oracle; sanitizers, loom and fuzzing cover what Miri cannot run.

## When to use

- Auditing a crate or module that contains `unsafe`, raw pointers, `transmute`, `MaybeUninit`, manual `Send`/`Sync`, `Pin` projections or FFI: "unsafe audit", "is this sound", "miri sweep", "UB hunt".
- A change touches `unsafe` and needs a soundness check before merge.
- Miri, a sanitizer or a crash report points at memory corruption and the failure needs classifying.

## When not to use

- Ordinary Rust review (errors, async, ownership, idioms; includes the `// SAFETY:` presence check): `review-lenses` (Rust language file) or `change-review`.
- Input-triggered panic or halt surface of a service: `crash-surface-review`. Broad vulnerability scan: `security-scan`. Triage of static-analysis output: `static-analysis-leads`.
- Writing the review rules for a bot: `review-rule-authoring`.
- Safe-only code: nothing to audit; do not run this on it.

## Requirements

Optional, free, local: a nightly toolchain with the miri component (`rustup toolchain install nightly`, `rustup component add miri rust-src --toolchain nightly`). Installing needs network access once; ask before installing. Without it, do the manual phases (inventory, taxonomy classification, SAFETY review) and say Miri was not run. Sanitizers need nightly with `-Zbuild-std`; loom and cargo-fuzz are dev-dependencies and are used only when the code calls for them. See [references/tooling.md](references/tooling.md).

## Steps

1. **Inventory.** List every `unsafe` block, `unsafe fn`, `unsafe impl` (especially `Send`/`Sync`), `extern` block, and raw-pointer or `transmute` use:
   `rg -n 'unsafe\s*(fn|impl|\{)|unsafe extern|extern\s+"C' --type rust`
   `rg -n 'transmute|from_raw|into_raw|as_ptr|as_mut_ptr|MaybeUninit|assume_init|set_len|get_unchecked' --type rust`
   Write a hit list: file:line, kind, first-guess taxonomy class, risk (high, medium, low).
2. **Baseline.** Run `cargo +nightly miri test` (default aliasing model, Stacked Borrows). Any failure is UB in the executed path: fix before going on.
3. **Escalate.** Rerun with strict provenance and symbolic alignment, then with a preemption rate for threaded code, then under Tree Borrows as a second model. The exact flag sets and how to read each outcome are in [references/tooling.md](references/tooling.md). Add `-Zmiri-disable-isolation` only for the specific tests that need the filesystem or clock, because it gives the interpreted program host access.
4. **Cover the gaps.** Miri runs one execution of pure Rust. Use loom for atomics weaker than `SeqCst` and lock-free structures, ASan/MSan/UBSan for FFI and tests Miri cannot run, TSan for real-thread integration tests, cargo-fuzz plus Miri replay for parsers of untrusted input.
5. **Classify every finding** against the 14 classes in [references/ub-taxonomy.md](references/ub-taxonomy.md) (aliasing, data race, use-after-free, uninitialized memory, invalid values, misalignment, Pin, FFI, Send/Sync, out-of-bounds, provenance, double free, contract violations, unwinding across `extern "C"`). The class decides the fix pattern; a symptom fix without the class is a patch.
6. **Fix minimally, then prove.** One root-cause fix per finding, no refactor. Rerun the triggering test under the strictest flag set that passed before, then the full suite. If Miri cannot run the path, the sanitizer or loom result is the proof; say which.
7. **Record each fix** as a bead:
   `BEAD: [class #] short description / FILE: path:line / ROOT CAUSE: one sentence / FIX: one sentence / PROOF: command and flag set that now passes`.
8. **Harden.** Add a `#[cfg(miri)]`-aware regression test per bead, put Miri in CI (default plus Tree Borrows pass), and review every remaining `unsafe` for the SAFETY standard below.
9. **Report** using the audit report format below.

## SAFETY comment standard

Every `unsafe` block gets a `// SAFETY:` comment within five lines above it that (1) names the invariant or UB class at stake, (2) says why it holds here, (3) says who guarantees it: caller contract, type system, a runtime check at a named place.

Reject: "this is fine", "we know what we're doing", "the caller ensures correctness" (which invariant?), "tested" (tests do not prove absence of UB), or no comment. For `unsafe fn`, the doc comment needs a `# Safety` section listing the caller's obligations. Keep the unsafe surface small: one safe wrapper type with a checked constructor, no raw pointers in the public API, explicit `unsafe impl Send/Sync` with the synchronization named.

## Decision rule for any Rust task

Unsafe in the change set: run Miri level 1 before moving on; if clean, run the strict-provenance level. Failure means stop, classify, fix, prove, then continue. No unsafe: carry on normally.

## Audit report format

```markdown
## UB audit: <crate/module>
Scope, `cargo +nightly miri --version`, date, flag sets run, what Miri could not cover.
| # | Class | File:line | Severity | Status |
Beads (one block each, format above).
Checklist: Miri in CI, SAFETY comments reviewed, regression test per bead, residual risk (FFI, concurrency, ignored tests).
```

## Verification

- Miri output (or the stated reason it was not run) for every flag set claimed, with the command text.
- Every finding has a class number and a proof line; every remaining `unsafe` has a SAFETY comment that passes the standard.
- Tests ignored for Miri (`cfg_attr(miri, ignore)`) are listed with the alternate proof.

## Pitfalls

- "Miri passed" proves only the executed paths and the flags used; it is the strongest cheap check, not a guarantee. A thin test suite means a thin audit: say so, add tests that reach the unsafe paths.
- Stacked Borrows and Tree Borrows are different models, not nested; code can fail one and pass the other. Treat a failure under either as something to explain.
- Fixing by silencing: adding `unsafe impl Send`, widening a lifetime or `#[allow]` to make Miri pass hides the bug.
- Declaring a foreign function safe (`safe fn` in `unsafe extern`) when it has caller preconditions.
- Running sanitizers on a non-nightly toolchain or without `-Zbuild-std`: the build fails or does nothing.
- Installing toolchains or components without asking: it changes the machine and needs network.
