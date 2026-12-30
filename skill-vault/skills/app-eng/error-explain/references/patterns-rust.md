# Rust error patterns

Explanations only; compile failures go to `build-fixer`, fixes to `debug-root-cause`. Compiler errors carry a code: `rustc --explain E0502` prints the official explanation offline and is the first thing to read.

## Compile-time (borrow checker, types, traits)

| Code / signature | Means | Typical cause | Direction of the real fix |
|---|---|---|---|
| E0382 `borrow of moved value` | value used after ownership moved | passing by value, then using again | borrow instead of moving, or clone when a copy is really intended |
| E0507 `cannot move out of borrowed content` / `out of index` | taking ownership through a reference | `let x = vec[i]` on a non-`Copy` type | borrow, `.get()`, `swap_remove`, `std::mem::take` |
| E0502 `cannot borrow as mutable because it is also borrowed as immutable` | overlapping shared and mutable borrows | reading and inserting into a map in one expression, iterator invalidation | end the shared borrow first (copy the needed value out) |
| E0499 `cannot borrow as mutable more than once` | two live mutable borrows | two `&mut` to one value, or to two halves of a slice | scope one borrow; `split_at_mut` for slices |
| E0597 `does not live long enough` / `lifetime may not live long enough` | reference outlives its value | returning a reference to a local, wrong lifetime bound | return an owned value or tie lifetimes correctly |
| E0106 `missing lifetime specifier` | ambiguous lifetime on a returned or stored reference | function returns a reference derived from several inputs | name the lifetime that the output borrows from |
| E0308 `mismatched types` | expected one type, found another | missing conversion, `&str` versus `String`, integer width | `.into()`, `parse()`, explicit conversion |
| E0277 `the trait bound {T}: {Trait} is not satisfied` | missing trait implementation or bound | missing `derive`, generic without a bound, `?` in a function that does not return `Result`/`Option` | derive or implement the trait, add the bound, align return types |
| E0277 `{T} cannot be sent between threads safely` / `cannot be shared` | non-`Send` or non-`Sync` type crosses threads | `Rc` or `RefCell` in a thread or async task | `Arc`, `Mutex` or `RwLock` |
| `future cannot be sent between threads safely` | a non-`Send` value is held across `.await` | a mutex guard or `Rc` alive at the await point | drop it before the `.await` |
| E0373 `closure may outlive the current function` | closure borrows a local but runs later | thread or task spawn | `move` the captured values |
| E0425 / E0412 / E0433 `cannot find value / type / crate` | name not in scope | missing `use`, missing dependency in `Cargo.toml`, wrong module path | `use` path, `Cargo.toml`, `mod` declarations |
| E0432 `unresolved import` | module path does not exist | missing `mod` declaration or `pub` | module tree and visibility |
| E0728 `await is only allowed inside async functions and blocks` | `.await` in sync context | missing `async`, no runtime in `main` | the enclosing function |
| `no method named {m} found` | trait providing the method not imported | missing `use Trait;` | the trait that defines the method |
| `no rules expected the token` | macro input does not match any rule | wrong separator or a trailing comma | the macro's documented syntax |

Never "fix" a borrow error with `unsafe`, or a type error with `.unwrap()`: both move the failure to runtime.

## Runtime panics

| Signature | Means | Where to look |
|---|---|---|
| `called Option::unwrap() on a None value` | an `unwrap` hit `None` | the frame with `unwrap`; why the value can be absent |
| `called Result::unwrap() on an Err value: {e}` | an `unwrap` hit an error | the printed `{e}` is the real error |
| `index out of bounds: the len is {n} but the index is {i}` | slice indexing past the end | the index computation; `.get()` returns an `Option` instead |
| `attempt to subtract with overflow` (debug builds) | integer overflow | arithmetic on unsigned values going below zero |
| `already borrowed: BorrowMutError` | `RefCell` borrowed mutably twice at runtime | overlapping `borrow_mut()` calls |

Get frames with `RUST_BACKTRACE=1` (or `full`); frames after `core::panicking` are the application's.
