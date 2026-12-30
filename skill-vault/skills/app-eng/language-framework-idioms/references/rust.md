# Rust

Assumes stable Rust; read `edition` in `Cargo.toml` (2021 or 2024) and `rust-toolchain.toml`, because the 2024 edition changes `unsafe` rules. Command-line tools: also [cli-tools.md](cli-tools.md).

## Detect

- `Cargo.toml`: `edition`, `rust-version`, `[workspace]`, dependencies (`tokio`, `axum` / `actix-web`, `sqlx` / `diesel`, `serde`, `clap`, `thiserror`, `anyhow`).
- `rust-toolchain.toml` for the channel; `clippy.toml` / `rustfmt.toml` for lint and format settings; `.sqlx/` for sqlx offline mode.

## Idioms

- **Own by default, borrow in parameters.** Store `String`, `Vec<T>`, `PathBuf`; accept `&str`, `&[T]`, `impl AsRef<Path>`. Use `Cow<'_, str>` when a function only sometimes allocates.
- Do not `.clone()` to silence the borrow checker; restructure the data flow (shorter borrows, split structs, indices, owned messages).
- **Make illegal states unrepresentable**: enums for states, newtypes for identifiers and units, constructors that validate.
- **Exhaustive `match` on business enums, no `_` arm**, so adding a variant forces every handler to decide.

  ```rust
  match command {
      Command::Start => start(),
      Command::Stop => stop(),
      Command::Restart => restart(),   // a new variant is a compile error, not a silent no-op
  }
  ```

- `#[must_use]` on functions whose result must not be dropped; `pub(crate)` for internal APIs; only the real contract is `pub`.
- Business logic in `lib.rs` (testable), a thin `main.rs` for wiring; modules by domain (`auth/`, `storage/`), not by kind (`models/`, `utils/`); workspaces for multi-crate projects.
- Elide lifetimes where the compiler allows; in complex signatures name them by meaning (`'conn`, `'input`). If a struct full of references gets hard, switch it to owned data.
- Iterators over index loops; generic input, concrete output (`fn read_all(r: &mut impl Read) -> io::Result<Vec<u8>>`).

## Errors

- Every fallible operation returns `Result<T, E>`; `Option<T>` only for genuinely optional values.
- Libraries define typed error enums with `thiserror`; applications use `anyhow` and add context at each step:

  ```rust
  let text = std::fs::read_to_string(&path)
      .with_context(|| format!("reading config {}", path.display()))?;
  ```

- Convert with `From` implementations and `?`.
- No `.unwrap()` in library code or request paths; `.expect("why this cannot fail")` only where an invariant guarantees it.

## Concurrency (tokio)

- Pin the tokio version; enable only the features you need.
- `tokio::spawn` for independent tasks (keep the `JoinHandle` or use a `JoinSet`); `join!` / `try_join!` when all must finish.
- `tokio::select!` drops the losing branches: every branch must be **cancellation-safe**. Reading into a buffer with `read` is safe; `read_exact` and other "complete" operations can lose partial data when cancelled. Keep such work in its own task, or hold state outside the `select!`.
- Never block the runtime: `spawn_blocking` for blocking I/O and CPU-heavy work.
- Do not hold a `std::sync::Mutex` guard across `.await`; release it before awaiting, or use `tokio::sync::Mutex` when the lock must span an await.
- Channels: `mpsc` for work queues, `broadcast` for fan-out, `watch` for latest-value state, `oneshot` for replies. Shared state: `Arc<Mutex<T>>` or `Arc<RwLock<T>>` with short critical sections.

## Unsafe and FFI

- `unsafe` only when no safe construct can do the job, with the unsafe boundary as small as possible and wrapped in a safe API.
- Every `unsafe` block has a `// SAFETY:` comment explaining why the invariants hold; every `unsafe fn` has a `# Safety` doc section stating the caller's obligations.
- **Edition 2024**: operations inside an `unsafe fn` need their own `unsafe { }` block (the `unsafe_op_in_unsafe_fn` lint warns by default); `extern` blocks are written `unsafe extern "C" { ... }`; attributes such as `no_mangle` are written `#[unsafe(no_mangle)]`.

  ```rust
  /// # Safety
  /// `ptr` must be non-null, aligned and point to an initialised `Widget`.
  unsafe fn widget_from_raw<'a>(ptr: *const Widget) -> &'a Widget {
      // SAFETY: the caller upholds the contract documented above.
      unsafe { &*ptr }
  }
  ```

- `#[repr(C)]` on types that cross the FFI boundary; validate pointers from foreign code before dereferencing; generate bindings with `bindgen`.
- Never use `unsafe` to bypass the borrow checker, for convenience, or to `transmute` between unrelated types.

## Performance

- Measure first: `criterion` benchmarks, `perf` / `flamegraph` / `samply` profiles.
- Avoid allocation in hot paths (reuse buffers with `clear()`); `SmallVec` / `ArrayVec` for usually-small collections; `#[inline]` only on small, hot library functions.

## Testing

- Unit tests in `#[cfg(test)] mod tests` beside the code; integration tests in `tests/` against the public API; `#[tokio::test]` for async.
- Property tests (`proptest`) for parsers and transformations; `mockall` for trait-based seams.
- Doc examples are compiled and run by `cargo test`; keep them correct.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `.unwrap()` in production paths | `?`, or `expect` with the invariant |
| `.clone()` to quiet the borrow checker | Restructure ownership |
| `_ =>` arm on a business enum | List every variant |
| `String` parameter where `&str` suffices | Borrow |
| Blocking call inside an async task | `spawn_blocking` |
| `std::sync::Mutex` guard held across `.await` | Drop before awaiting, or `tokio::sync::Mutex` |
| `unsafe` without `// SAFETY:` | Document or remove it |
| Error type `Box<dyn Error>` in a library's public API | `thiserror` enum |

## Closing chain

```bash
cargo fmt --all --check
cargo clippy --all-targets --all-features -- -D warnings
cargo test --all-features
cargo build --release                  # when release behaviour or features matter
cargo sqlx prepare --check             # only with sqlx offline mode
```

Then list the `unsafe` blocks touched by the change (`grep -rn "unsafe" src/`) and confirm each has a `// SAFETY:` comment.
