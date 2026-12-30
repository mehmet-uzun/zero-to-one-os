---
name: crypto-secret-handling-audit
description: "Audit crypto-adjacent code for timing side channels and secret lifetime (zeroization, copies). Türkçe: sabit zamanlı karşılaştırma, yan kanal, anahtar bellekten silme, sır ömrü, zeroize denetimi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Crypto and secret handling audit

Two audits for code that handles keys, passwords, tokens, seeds or MACs: (A) does secret data influence timing, and (B) how long do secret copies live and are they really cleaned up.

## When to use

- Reviewing code that compares MACs, tokens, passwords or signatures, or implements or wraps a cryptographic primitive.
- Reviewing key, password or seed handling in memory: buffers, structs, serialization, error and log paths.
- A request such as "is this comparison constant time", "does this wipe the key", "could this leak through timing or a core dump".

## When not to use

| The user wants | Use instead |
|---|---|
| General secure coding rules, choosing algorithms, password hashing setup | `secure-coding` |
| Secrets committed to a repo or history, rotation after a leak | `secrets-management` |
| Vault or secret-store design, rotation policy | `secrets-management` and the infrastructure skills |
| Authorization bugs | `authz-bypass-review` |
| Dependency or CI risk | `supply-chain-audit` |
| Designing a protocol or threat model | `threat-model` |

## Steps

1. Inventory secrets: list each key, password, token, seed, nonce or derived value, where it is created, copied, stored, serialized and destroyed. Mark every input as `public` or `secret` before any finding is written.
2. Audit A, timing. Follow [references/timing-checklist.md](references/timing-checklist.md): secret-dependent branches, early exits, table lookups indexed by secrets, division or modulo on secrets, variable-time comparison, parsing shortcuts, and logging of secret-derived values.
3. Audit B, lifetime. Follow [references/zeroize-checklist.md](references/zeroize-checklist.md): trace each secret across stack, heap, registers, struct copies, serialization, string conversion, logs and error paths; find missing cleanup and cleanup a compiler can remove.
4. Decide reachability: a leak counts only if an attacker can observe it (remote timing, co-resident process, core dump, swap, crash report, log). Public-input branching is not a finding.
5. Gather evidence at the strongest level available: source control flow first; compiler output or disassembly (`objdump -d`, `cargo asm`, compiler explorer) and dynamic tools (valgrind-style secret taint checks, dudect-style statistical timing tests) when installed. Say which level backs each finding.
6. Recommend the narrowest fix: use the language's constant-time and wiping primitives (see the checklists) rather than hand-rolled loops.

## Report format

Per finding: kind (timing or lifetime), location, secret involved, what is observable and by whom, evidence level (source, assembly, tool), fix with the primitive to use, and a test (timing harness, memory-scan test, or unit test over the wrapper).

## Verification

- Each finding separates the secret input from public inputs and names the observer.
- Claims about compiler behavior cite the compiler, flags and the assembly or IR excerpt, or are marked "source-level only, not confirmed in compiled output".
- Each fix uses a vetted primitive and keeps tests green; timing fixes are rechecked in compiled output where possible.

## Pitfalls

- Flagging every `==` in the codebase; only comparisons where an attacker controls one side and the other is secret matter.
- Assuming a manual zeroing loop survives optimization; dead-store elimination removes it. Use the volatile or library wiping primitive.
- Forgetting copies: `String` or immutable objects, clones, buffers growing by reallocation, serializers, `Debug` or `toString` output, error messages.
- Garbage-collected runtimes cannot guarantee wiping; recommend short lifetimes, mutable byte buffers, and OS-level protection, and say the limit.
- Demanding assembly proof when no tool is available; report source-level findings as such.
