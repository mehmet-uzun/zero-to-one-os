# Rust deep dives: type-state, zero-cost APIs, property and snapshot tests

Load after [rust.md](rust.md) when the change needs one of these. Dependencies named here are optional; add one only if the repository already uses it or the user agrees. Versions are examples: read the project's `Cargo.toml`.

## Type-state: lifecycle encoded in types

Model each state as its own type; transitions consume `self` and return the next state, so illegal transitions do not compile.

```rust
pub struct RequestBuilder<State> { url: String, headers: HeaderMap, _state: PhantomData<State> }
pub struct NeedsUrl; pub struct Ready;

impl RequestBuilder<NeedsUrl> {
    pub fn url(self, url: impl Into<String>) -> RequestBuilder<Ready> {
        RequestBuilder { url: url.into(), headers: self.headers, _state: PhantomData }
    }
}
impl<S> RequestBuilder<S> {            // available in every state
    pub fn header(mut self, k: HeaderName, v: HeaderValue) -> Self { self.headers.insert(k, v); self }
}
impl RequestBuilder<Ready> {           // only once the required steps are done
    pub async fn send(self, client: &Client) -> reqwest::Result<Response> { /* ... */ }
}
```

- File-like resources work the same way: `File<Open>` can `lock_exclusive` into `File<Locked>`; only `File<Locked>` has `read` and `write`; `File<Closed>` has no methods.
- **Use type-state when the call site knows the state statically.** If the state comes from config or runtime data, or sits in a heterogeneous collection or behind dynamic dispatch, use an enum with a tag. `Option` and `Result` are already small state machines.

## Zero-cost, explicit-allocation APIs

Apply on paths a profile or benchmark shows to be hot; elsewhere the clearer allocation wins. Do not force output buffers on functions that logically return owned data.

- Accept borrowed types (`&[T]`, `&str`, `&Path`); return borrowed data when possible; `Cow<'_, str>` when only some inputs need an allocation.
- Caller-provided output buffer (`fn process(input: &[u8], output: &mut [u8]) -> usize`) for zero-allocation paths.
- `Vec::try_reserve` returns a `Result` instead of aborting; `SmallVec` and `ArrayVec` for usually-small collections (`ArrayVec::try_push` gives a typed error instead of a panic).
- Move out of `&mut` without cloning: `std::mem::take`, `std::mem::replace`, `Option::take`. A `.clone()` whose only purpose is to satisfy the borrow checker behind `&mut self` is almost always one of these.
- Pre-size with `with_capacity` or `reserve`; in a loop hoist a scratch buffer and `clear()` it (capacity stays); format into an existing buffer with `write!`.
- Arenas: `bumpalo` for mixed types with one lifetime (parsers, request-scoped work), `typed-arena` for one type, `allocator_api` is nightly only.
- Compile-time work: `const fn` for pure value computation, `const { assert!(N > 0) }` blocks (1.79+) for inline assertions, const generics for type-level sizes (`Buffer<const N: usize>`), proc macros only when generating types or impls.
- Layout: `#[repr(C)]` for C ABI layout; `#[repr(C, packed)]` only for wire formats and FFI, and never take a reference to a packed field (use `ptr::read_unaligned` or store byte arrays and `from_le_bytes`). Prefer `zerocopy` for safe zero-copy parsing over hand-written `unsafe`.
- Cleanup: `Drop` for RAII; `scopeguard::guard` plus `ScopeGuard::into_inner` on success gives "cleanup only on error"; `defer!` runs always. `Drop` cannot return an error: report it instead of discarding it. Locals drop in reverse declaration order and struct fields in declaration order; when one resource must outlive another, encode the order (field order or an explicit `drop`).
- `#![no_std]` with `extern crate alloc` only when allocation control is a real requirement.

## Property tests (proptest) and snapshot tests (insta)

| Want to test | Use |
|---|---|
| One behaviour with a known input | `#[test]` and `assert_eq!` |
| All inputs of a shape work | `proptest!` |
| Output structure stays stable across refactors | `insta::assert_*_snapshot!` |
| Parser or serializer round trip | `proptest!` (round-trip property) |
| Interleavings under concurrency | `loom` |
| Performance regressions | `criterion` |

Where tests live: private behaviour in `#[cfg(test)] mod tests`; public API in `tests/*.rs` (each file sees only `pub` items); examples as doctests (`cargo nextest run` skips them, so also run `cargo test --doc`); `#[should_panic(expected = ...)]` only when panicking is the documented contract. In the 2024 edition `std::env::set_var` is `unsafe`: inject configuration instead of mutating process state.

### proptest

```rust
proptest! {
    #[test]
    fn parse_render_roundtrips(red in 0u8..=255, green in 0u8..=255, blue in 0u8..=255) {
        let color = Color { red, green, blue };
        prop_assert_eq!(parse(&render(&color)).expect("render output parses"), color);
    }
}
```

Properties to try mechanically:

- Parser: round trip `parse(render(x)) == x`; no panic on arbitrary input; idempotence; whitespace insensitivity where applicable.
- Serializer: output length bound; allowed character set.
- Collection operation: identity, idempotence (`op(op(x)) == op(x)`), commutativity, length relations.
- Numeric: monotonicity (`a <= b` implies `f(a) <= f(b)`), identity element.

Strategies: `any::<T>()`, ranges, `prop::sample::select`, `prop::collection::vec`, `prop_map`, `prop_flat_map`, `prop_oneof!`, regex strings (`r"[a-z]{3,10}"`). Avoid `prop_filter` over wide spaces (it breaks shrinking); shape the strategy directly. `#[derive(Arbitrary)]` from `proptest-derive` with per-field `#[proptest(strategy = "...")]`.

State-machine tests (`proptest-state-machine`): define a reference model (for example `VecDeque`), fuzz operations against both the model and the system under test, and check invariants after each step; this is the technique for complex containers.

Failures are written to `proptest-regressions/`: commit that directory so fixed bugs stay fixed. Write the property first, derive the unit test second.

### insta

- `assert_snapshot!` for strings (help text, errors, generated code), `assert_debug_snapshot!`, `assert_json_snapshot!`, `assert_yaml_snapshot!`; inline snapshots with `@"..."` for short values.
- Redact unstable fields (`{".id" => "[uuid]", ".created_at" => "[timestamp]"}`) or scope regex filters with `Settings::bind`.
- Workflow: first run writes `.snap.new`; review with `cargo insta review`; commit accepted snapshots. CI should fail when a `*.snap.new` file exists.
- Anti-patterns: unstable output (`HashMap` order: use `BTreeMap` or sort), huge snapshots when three fields matter, snapshots that encode call counts (use a real assertion), `cargo insta accept --all` without reading the diff, snapshotting random inputs.

## Pitfalls

- Type-state forced onto runtime-selected state: you end up in `Box<dyn Trait>` anyway; use an enum.
- Arena or zero-allocation APIs in code that allocates once and exits.
- `#[repr(packed)]` on ordinary domain types.
- Proptest `prop_filter` rejecting most samples; property tests with no committed regression directory.
