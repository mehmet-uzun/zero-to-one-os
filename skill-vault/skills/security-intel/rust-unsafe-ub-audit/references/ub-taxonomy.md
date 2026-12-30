# Rust UB taxonomy

Classify each finding with one number. Columns: root cause, typical triggers, whether Miri sees it, fix pattern.

| # | Class | Root cause and triggers | Miri | Fix pattern |
|---|---|---|---|---|
| 1 | Aliasing (Stacked/Tree Borrows) | `&mut` while another reference to the same place is live; raw pointer used after the reference it came from was invalidated; `from_raw_parts_mut` on overlapping ranges; writing through `&T as *const _ as *mut _` | yes | `UnsafeCell` for all interior mutability; derive pointers from `UnsafeCell::get()` or `addr_of_mut!`; never cast `&T` to `*mut T` |
| 2 | Data race | non-atomic accesses from two threads, one a write, no happens-before; `unsafe impl Sync` over `Cell`/`UnsafeCell` without a lock | yes (default on) | `Mutex`/`RwLock`/atomics; loom for lock-free; TSan for integration tests |
| 3 | Use after free, dangling | raw pointer outlives allocation; `Vec` growth invalidates `as_ptr()` pointers; `Box::into_raw` then wrong `from_raw`; moved pinned value | yes | tie validity to a lifetime (`PhantomData<&'a T>`), arena allocation, keep owner alive |
| 4 | Uninitialized memory | `assume_init` before every byte is written; `mem::uninitialized`; reading padding via `transmute`; `Vec::set_len` past initialized elements | yes (per byte) | `MaybeUninit::write` then `assume_init`; zero-init when acceptable; never transmute structs with padding |
| 5 | Invalid values | `bool` not 0/1, `char` out of range, bad enum discriminant, `NonZero` holding 0, null/dangling `&T`, non-UTF-8 `str`, null `fn` | yes | validate before conversion; `TryFrom` at boundaries; no `transmute` to enums |
| 6 | Misaligned access | `*const u8` cast to `*const u64` and read; references to `repr(packed)` fields; arbitrary buffer offsets | yes (symbolic check helps) | `read_unaligned`/`write_unaligned`; `bytemuck` or `zerocopy` |
| 7 | Pin invariants | moving a pinned value after self-references exist; `Unpin` on self-referential type; careless `Pin::new_unchecked` | partial (only when the pointer is used) | `pin_project(_lite)`; review every `new_unchecked` |
| 8 | FFI boundary | foreign code returns uninitialized or null into `&T`; wrong `repr(C)` layout; non-`repr` enum across the boundary; foreign writes through a pointer Rust treats as immutable; `safe fn` declared for a function with preconditions | limited (cannot run foreign code) | validate returns (`NonNull::new`), `CStr`/`CString`, wrap each call in a checked safe function, layout checks in CI; ASan/MSan |
| 9 | Wrong `Send`/`Sync` | `unsafe impl Send` over `*mut T` or `Rc` without proof; `Sync` over `UnsafeCell` without lock | yes via the resulting race | do not implement manually unless a SAFETY comment names the synchronization; `PhantomData<*const ()>` to opt out |
| 10 | Out of bounds | `offset`/`add` past the allocation; `from_raw_parts` with too large `len`; size arithmetic overflow giving an undersized allocation | yes | `checked_add`/`checked_mul`; validated lengths; safe indexing and iterators |
| 11 | Provenance | `ptr as usize as *const T` round trip; `from_exposed_addr` without `expose_provenance` | yes (strict provenance) | `expose_provenance`/`with_exposed_provenance`, or strict-provenance APIs |
| 12 | Double or invalid free | `Box::from_raw` twice; manual `dealloc` after free; `ManuallyDrop` dropped and also owned | yes | single ownership via RAII; document drop responsibility for `ManuallyDrop` |
| 13 | Library or unsafe-contract violation | breaking a documented `# Safety` precondition: `from_utf8_unchecked` on bad bytes, `set_len` over uninitialized, inconsistent `Ord` in `BTreeMap` | partial (sees downstream UB only) | read each callee's `# Safety`; state it in your SAFETY comment; use the safe API when in doubt; proptest or fuzzing |
| 14 | Unwinding across `extern "C"` | panic inside an `extern "C"` callback; foreign unwinding (`longjmp`, C++ exceptions) through Rust frames. Since Rust 1.81 a Rust panic reaching `extern "C"` aborts rather than unwinding into foreign frames (not UB, still a crash) | partial | `catch_unwind` at every FFI entry returning an error code; `extern "C-unwind"` only when both sides support it |

Coverage summary: Miri catches 1 to 6 and 9 to 12 well; 7, 8, 13 and 14 need manual review or other tools. Complementary tools by class: 2 and 9 loom/TSan, 3/10/12 ASan, 4 MSan, 6 UBSan, 8 ASan/MSan and layout checks, 13 proptest and fuzzing.

## Common fixes (before and after)

```rust
// 4: uninitialized
let x: T = unsafe { std::mem::uninitialized() };                 // UB
let x: T = { let mut u = MaybeUninit::<T>::uninit(); u.write(v); unsafe { u.assume_init() } };

// 11: provenance
let back = (ptr as usize) as *const T;                           // provenance lost
let back = std::ptr::with_exposed_provenance::<T>(ptr.expose_provenance());

// 8: FFI null into a reference
let r = unsafe { &*ffi_call() };                                 // UB if null
let r = NonNull::new(unsafe { ffi_call() }).ok_or(Error::NullFromFfi)?;
```
