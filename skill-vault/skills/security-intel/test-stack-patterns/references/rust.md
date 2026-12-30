# Rust

## RED with a compiling placeholder

```rust
pub fn add(a: i32, b: i32) -> i32 { todo!() }
#[cfg(test)]
mod tests { use super::*; #[test] fn adds() { assert_eq!(add(2, 3), 5); } }
// cargo test panics at "not yet implemented": the right red
```

## Unit and integration tests

- Unit tests in `#[cfg(test)] mod tests` next to the code, descriptive names. Integration tests in `tests/*.rs` (each file is its own binary; shared helpers in `tests/common/mod.rs`).
- Prefer `assert_eq!` over `assert!` for better messages. Tests may return `Result<(), Box<dyn Error>>` and use `?`.
- Errors: assert on the variant with `matches!(err, ConfigError::ParseError(_))`. Prefer testing `Result::is_err()` over `#[should_panic]`; when panicking is the contract use `#[should_panic(expected = "...")]`.
- Floats: compare with an epsilon, not `==`.

## Parameterized and property-based

- `rstest`: `#[rstest] #[case("hello", 5)] #[case("", 0)]` and `#[fixture]` for shared setup.
- `proptest`: round-trips (`decode(encode(x)) == x`), sort preserves length and order, custom strategies for domain inputs (`valid_email()`); keep examples alongside.

## Async

`#[tokio::test]`; time-dependent logic with `tokio::time::pause()` or `timeout`, not sleeps.

## Mocking

Trait-based mocks with `mockall` (`#[automock]`, `expect_find_by_id().with(eq(42)).times(1).returning(...)`); give each branch its own expectation (found, none). Prefer a real in-memory implementation when it exists.

## Doc tests as executable documentation

Examples in `///` blocks run under `cargo test --doc`; use `no_run` for examples that need an environment. Count them as documentation tests, not as a replacement for behavior tests.

## Commands and coverage

```bash
cargo test                      cargo test --lib         cargo test --test api_test
cargo test -- --nocapture       cargo test --doc         cargo test --no-fail-fast
cargo llvm-cov --fail-under-lines 80      # needs cargo-llvm-cov installed by the project
cargo fmt --check && cargo clippy -- -D warnings
```
Hints: critical logic 100%, public API 90%+, general 80%+; exclude generated and FFI bindings. Do not use `sleep`; use channels or barriers.
