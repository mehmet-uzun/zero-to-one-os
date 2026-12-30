# Timing side-channel checklist (audit A)

Review each place a secret flows through. Public inputs (lengths, public keys, ciphertext, protocol messages) may branch freely.

| Pattern | Why it leaks | Safer shape |
|---|---|---|
| `==`, `memcmp`, `strcmp`, `Arrays.equals`, `bytes ==` on MAC, token, password hash | returns at first differing byte | constant-time compare: `hmac.compare_digest` (Python), `crypto.timingSafeEqual` (Node), `subtle.ConstantTimeCompare` (Go), `subtle` crate `ct_eq` (Rust), `MessageDigest.isEqual` (Java), `CRYPTO_memcmp` (OpenSSL), `hash_equals` (PHP) |
| `if` or loop bound depends on a secret | branch timing, instruction cache | branch-free select or mask arithmetic |
| Early return on first failed check (padding, MAC, length per byte) | tells the attacker which step failed | check everything, then decide once; return one generic error |
| Table or array index by secret | cache-line access pattern | bitsliced or constant-time lookup scanning the whole table |
| Division, modulo, variable shifts on secrets | variable-latency instructions on some CPUs | constant-time arithmetic from the crypto library |
| Secret-dependent loop count or memory allocation size | observable duration and allocator behavior | fixed-size buffers, fixed iteration counts |
| Parsing shortcuts (`int()` or decode of secret strings, comparisons after format checks) | timing depends on content | fixed-format decoding in a vetted library |
| Logging, metrics, exception text containing secret-derived values | disclosure through side channel | log identifiers, never values or lengths of secrets |
| Compiler-introduced branches in "constant-time" source | optimizer converts masks to branches | inspect compiled output at the release optimization level; use library primitives built for it |

Prefer the platform crypto library over custom code. Report only where the attacker can measure (network, co-tenant, shared cache, local process).
