# Miri, sanitizers, loom, fuzzing

## Install (nightly, once; needs network)

```bash
rustup toolchain install nightly
rustup component add miri rust-src --toolchain nightly
cargo +nightly miri --version
```

## Miri levels

| Level | Command | Reading the result |
|---|---|---|
| 1 default (Stacked Borrows) | `cargo +nightly miri test` | fail = definite UB on the executed path: fix first |
| 2 strict | `MIRIFLAGS="-Zmiri-strict-provenance -Zmiri-symbolic-alignment-check -Zmiri-backtrace=full" cargo +nightly miri test` | pass 1, fail 2 = provenance or alignment bug |
| 3 audit (threads) | level 2 flags plus `-Zmiri-preemption-rate=0.1` | more thread interleavings sampled; races surface |
| 4 second model | level 3 flags plus `-Zmiri-tree-borrows` | models are not nested; a failure in either needs an explanation (fragile aliasing or a model difference) |

Other forms: `cargo +nightly miri nextest run`, `cargo +nightly miri test -- test_name`, `cargo +nightly miri run`. Different seeds explore different schedules: `-Zmiri-many-seeds`.

Isolation: Miri blocks the filesystem, network and clock by default. `-Zmiri-disable-isolation` gives the interpreted program host access; use it per test, not for the whole sweep. Gate Miri-incompatible tests with `#[cfg_attr(miri, ignore)]` or `#[cfg(not(miri))]` and list them in the report.

Limits: no foreign code, no inline assembly, one execution per run (not exhaustive), slow (expect 10 to 100 times). Miri finding something is strong evidence of UB; Miri passing is evidence for the exercised paths only.

## CI

```yaml
miri:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: dtolnay/rust-toolchain@nightly
      with: { components: "miri, rust-src" }
    - run: MIRIFLAGS="-Zmiri-strict-provenance -Zmiri-symbolic-alignment-check -Zmiri-backtrace=full" cargo +nightly miri test
    - run: MIRIFLAGS="-Zmiri-tree-borrows -Zmiri-strict-provenance -Zmiri-symbolic-alignment-check -Zmiri-backtrace=full" cargo +nightly miri test
```

## Sanitizers (real execution, nightly, `-Zbuild-std`, 2 to 15 times slower)

```bash
T=$(rustc -vV | sed -n 's/^host: //p')
RUSTFLAGS="-Zsanitizer=address"  cargo +nightly test -Zbuild-std --target "$T"   # UAF, overflow, double free, leaks
RUSTFLAGS="-Zsanitizer=thread"   cargo +nightly test -Zbuild-std --target "$T"   # races in real-thread and FFI tests
RUSTFLAGS="-Zsanitizer=memory -Zsanitizer-memory-track-origins" cargo +nightly test -Zbuild-std --target "$T"  # uninit reads; every C dependency must be instrumented (Linux)
RUSTFLAGS="-Zsanitizer=undefined" cargo +nightly test -Zbuild-std --target "$T"
```
Use these where Miri cannot run: FFI, heavy I/O, integration tests. Linux has the best support; ASan works on macOS; they do not catch aliasing violations (Miri's job).

## Loom (all interleavings of a bounded program)

Use for atomics weaker than `SeqCst`, custom locks, lock-free queues and stacks. Skip for code that only uses `Mutex`/`RwLock` correctly, and for async runtimes.

```toml
[dev-dependencies]
loom = "0.7"
```
```rust
#[cfg(loom)] use loom::sync::atomic::{AtomicUsize, Ordering};
#[cfg(not(loom))] use std::sync::atomic::{AtomicUsize, Ordering};

#[cfg(loom)]
#[test]
fn increments_are_not_lost() {
    loom::model(|| { /* spawn loom::thread, join, assert */ });
}
```
Run: `RUSTFLAGS="--cfg loom" cargo test --lib --release -- loom`. Loom checks ordering and atomicity over all schedules; Miri checks one execution for UB. Run both on lock-free code.

## Fuzzing for untrusted-input parsers

```bash
cargo install cargo-fuzz && cargo fuzz init
cargo +nightly fuzz run <target> -- -max_total_time=300
cargo +nightly fuzz tmin <target> artifacts/<target>/crash-<id>
```
Pipeline: minimize the crashing input, add it as a regression test, replay under Miri to tell a safe panic from UB.

## Tool choice

Pure Rust: Miri full flags; add loom for atomics, proptest or cargo-fuzz for parsers. FFI: ASan and MSan on integration tests, Miri on the Rust-side handling, layout checks in CI. I/O-heavy: TSan, and Miri with isolation disabled only where unavoidable. When unsure, run Miri; when Miri cannot run it, test a Miri-runnable reduction under Miri and the real thing under a sanitizer.
