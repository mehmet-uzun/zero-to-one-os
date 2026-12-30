---
name: fuzzing-harness-design
description: "Choose fuzz targets and write deterministic harnesses (libFuzzer, Atheris, cargo-fuzz, Go native) with sanitizers, corpus, dictionary and crash minimization. Fuzzing harness yazımı, parser fuzz, çökme girdisi küçültme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Fuzzing harness design

Turn raw fuzzer bytes into meaningful, deterministic calls into a high-value target, then treat every crash as a lead for root-cause analysis.

## When to use

- A parser, decoder, deserializer, protocol or file-format handler, importer, state machine or other boundary API takes untrusted or complex input and has no fuzz or property tests.
- You want to find crashes, hangs, memory errors or invariant violations that example-based tests miss.
- A past crash needs a regression harness plus a minimized reproducer.

## When not to use

- Choosing which example cases to write: `test-case-design`. Language property-test idioms and fixtures: `test-stack-patterns`.
- Comparing two implementations on common idioms: `reference-differential-probe`.
- Proving existing tests catch bugs (mutation score): `test-gap-analysis`.
- Writing exploit code or attacking systems you do not own: out of scope. Fuzz only your own code or targets you are authorized to test, offline.

## Requirements

A toolchain for the language: Clang with libFuzzer (`-fsanitize=fuzzer`), `cargo-fuzz`, Go 1.18+ (`go test -fuzz`), Atheris or Hypothesis for Python, jazzer for JVM. All free and local; AFL++ is optional for long campaigns. Fuzzing uses CPU: set limits (see Steps 5 and 7).

## Steps

1. **Pick the target.** Rank by (reach of untrusted input) x (code complexity) x (cost of a bug): parsers and decoders first, then protocol handlers, state machines, serialization round trips, importers, boundary APIs. Skip thin wrappers and code behind a network or clock.
2. **Define the property.** At minimum "never crashes, hangs or trips a sanitizer". Add real invariants when they exist: `decode(encode(x)) == x`, parser and a second parser agree, output is valid under the schema, resource use is bounded.
3. **Write the harness** (one entry function, no global state carried between calls):
   - Convert bytes to structured input deterministically (length-prefixed fields, a data-consumer helper, or a structure-aware generator) so one input always means the same call.
   - Reset or recreate state per call; seed any randomness from the input.
   - No network, filesystem writes outside a scratch dir, wall-clock time, threads or sleeps.
   - Do not catch broad exceptions or ignore error returns; only expected, documented input-rejection errors may be caught, narrowly. A harness that swallows bugs finds nothing.
   - Reach past the first parse layer: feed bytes that get valid headers through to deep code (valid-prefix wrapper, checksum fixer, or structure-aware mutation).
   - Templates per language: `references/harness-templates.md`.
4. **Build with sanitizers.** Memory-unsafe languages: AddressSanitizer plus UndefinedBehaviorSanitizer; add MemorySanitizer in a separate build if needed. Keep debug info and coverage instrumentation on.
5. **Seed and run.** Seed corpus from real valid samples and regression test fixtures, small and varied; add a dictionary of format tokens (magic bytes, keywords, delimiters). Run with limits: input length cap, per-input timeout, RSS limit, a bounded duration (`-max_total_time=300` first).
6. **Check coverage, not just no-crash.** Look at what the run covered; if the deep code is cold, fix the harness (step 3), the seeds or the dictionary before running longer. Merge and minimize the corpus (`-merge=1`) and keep it in the repo or CI cache.
7. **Handle a crash.** Reproduce from the saved input, minimize it (`-minimize_crash=1`, `cargo fuzz tmin`, `go test` shrinks automatically), then do root-cause analysis with a debugger or a failing unit test. Fuzz output is a lead, not a verdict: confirm the cause, classify the impact, fix, and keep the minimized input as a regression test and corpus entry.
8. **Run in CI** as a short smoke (regression corpus replay on every change, a few minutes of new fuzzing on a schedule), with timeouts and no secrets.

## Verification

- The harness builds and runs 60 seconds without a harness-caused crash; coverage grew during the run and covers the target's deep branches.
- A deliberately planted bug (or a known past crash) is found within the time budget; if not, the harness is too shallow.
- Every crash has a minimized reproducer, a root cause and a regression test; none is dismissed as "fuzzer noise" unconfirmed.
- The harness is deterministic: re-running a saved input gives the same result twice.

## Pitfalls

- Harness swallows errors, skips important state, or only exercises the shallow syntax check.
- Targets with global state, singletons, time or network dependence give irreproducible crashes.
- Huge seed files and no length cap make runs slow; small diverse seeds win.
- Treating a timeout or out-of-memory as a bug without asking whether the input is legitimately expensive.
- Running a fuzzer without time, memory and CPU limits on a shared machine.
- Fuzzing third-party or production services: never; local builds of code you own only.

## References

- `references/harness-templates.md`: libFuzzer, cargo-fuzz, Go, Python templates and command lines.
