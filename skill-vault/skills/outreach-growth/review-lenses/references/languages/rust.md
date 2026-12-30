# Rust review notes

Load with `universal.md`. Only Rust specifics are here.

## Before reviewing

Prerequisite gate (prefer the project's own CI commands): `cargo check`, `cargo clippy -- -D warnings`, `cargo fmt --check`, `cargo test`. If any fails, report that first. Optional: `cargo audit`, `cargo deny check` when installed.

## Risk signals

- `unsafe` blocks; `#[allow(...)]` on lints, especially `clippy::` ones, without a reason.
- `.unwrap()` / `.expect("")` outside tests; `TODO` near `unsafe` or ownership code.

## Safety and security

- `unsafe` without a `// SAFETY:` comment stating the invariant that makes it sound.
- `std::mem::transmute`: almost always wrong; needs strong justification.
- `from_utf8_unchecked` on external data.
- `unwrap()` on parsing of user input: a panic is a denial-of-service in a server.
- SQL or command strings built with `format!`; user paths without canonicalization and a prefix check.
- Deserializing untrusted data without size or depth limits.

## Errors

- `let _ = result;` on a `#[must_use]` value silences an error.
- `return Err(e)` without `.context()` / `.map_err()`.
- `panic!`, `todo!`, `unreachable!` on production paths for recoverable conditions; use `Result`.
- `.expect("...")` messages must state the invariant that guarantees success.
- `unwrap_or_default()` where the default hides a real error.
- Libraries: typed error enums (for example with `thiserror`), not `Box<dyn Error>`; applications may use an `anyhow`-style context error.
- `impl Drop` that can panic (aborts during unwinding).
- A value whose cleanup needs a context a bare `Drop` cannot reach (heap, VM, handle table) that stays live across a branch, `?`, `break` or `continue` with no guard covering every exit: bind it into a guard instead of placing a release per branch. A real leak on some path is HIGH; a guard-style preference is LOW. A straight line with no branch between acquire and release is fine as is.

## Concurrency and async

- Blocking calls in async code (`std::thread::sleep`, `std::fs`, `std::net`): use the runtime's async equivalents or a blocking pool.
- `std::sync::Mutex` guard held across `.await`: blocks other tasks; use the async mutex or drop the guard first.
- Spawned task's `JoinHandle` dropped: its panic or error goes unseen.
- Unbounded channels without a reason; prefer bounded ones.
- `PoisonError` from `.lock()` ignored.
- Nested locks without a consistent order; missing `Send`/`Sync` bounds on shared types.
- `Rc` in multi-threaded code (the compiler stops it, but the design question remains).

## Ownership and API shape

- `.clone()` to satisfy the borrow checker without understanding why; cloning large values in hot paths (consider references or `Cow`).
- Taking `String` / `Vec<T>` where `&str` / `&[T]` (or `impl AsRef<str>`) suffices.
- `Box<dyn Trait>` where `impl Trait` or generics avoid allocation; `Arc<Mutex<T>>` where ownership could be simpler or message passing fits.
- `pub` fields on structs that have invariants: use constructors and accessors.
- Wildcard `_ =>` on business enums hiding new variants.

## Performance

- Allocation in loops (`to_string`, `format!`, new `Vec`); `Vec::new()` when the size is known (`with_capacity`).
- `collect::<Vec<_>>()` followed by `.iter()`: chain iterators.
- Mutex contention on a hot path: `RwLock` for read-heavy data, or sharding.

## Idioms

- `?` over manual `match` for propagation; `if let` / `let else` for single-variant matches.
- Public items without `///` docs in libraries.
- Clippy lints treated as required; each `#[allow(clippy::...)]` justified.
