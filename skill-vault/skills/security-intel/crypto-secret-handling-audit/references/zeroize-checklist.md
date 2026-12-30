# Secret lifetime and zeroization checklist (audit B)

1. Birth: where the secret enters (env, file, KMS response, user input, derivation). Prefer one owner, mutable byte buffer, short lifetime.
2. Copies to hunt: function arguments passed by value, struct clones, `String` or immutable string conversion, buffer reallocation (the old block stays), serializers and JSON dumps, ORM or cache layers, logs, panic and exception messages, `Debug` or `toString`, core dumps, swap, crash reports.
3. Death: every exit path (success, error, early return, panic, exception, cancelled task) must wipe. Look for cleanup only on the happy path.
4. Optimizer risk: a plain `memset`, `fill` or loop before `free` or scope end is a dead store and may be removed. Safe primitives: `explicit_bzero`, `memset_s`, `OPENSSL_cleanse`, `SecureZeroMemory`, Rust `zeroize` crate (`Zeroizing<T>`, `ZeroizeOnDrop`), Go `clear` plus keeping data in `[]byte`, libsodium `sodium_memzero` and `sodium_mlock`.
5. Struct and move semantics: in Rust, moves copy bytes; derive `Clone`, `Debug`, `Serialize` on secret types is a finding unless intended. In C++, destructors that do not wipe, `std::string` small-buffer copies, `std::vector` growth.
6. Memory protection: for long-lived keys consider `mlock` or `sodium_mlock`, `MADV_DONTDUMP`, disabling core dumps; state when not applicable.
7. Managed runtimes (JVM, .NET, Python, JS): wiping is best effort. Use `char[]` or `byte[]` and overwrite after use, `SecureString` limits, avoid interning, and document the residual risk.
8. Evidence ladder: source control flow, then IR or assembly showing the wipe is gone (`clang -S -emit-llvm`, `objdump -d`), then runtime check (core dump or memory scan for a canary secret in a test build, sanitizer observations).
9. Report only when the lifetime creates a realistic disclosure path or breaks a stated invariant (key must not outlive session).
