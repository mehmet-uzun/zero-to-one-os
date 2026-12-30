# Slop patterns, report axes and risk tiers

## Cleanup pass: what to look for in every changed hunk

| Pattern | Typical form | Usual action |
|---|---|---|
| Narrative comment | `// increment counter` above `count++`, comment restating the next line, syntax explanation, change-log prose, plan-phase labels, banners | Delete (SAFE); full policy and the never-touch list in `comment-policy.md` |
| Phantom defensive check | null guard on an already-validated value, `try/catch` around code that cannot throw, branch for a state that cannot occur, abnormal for the surrounding module | Remove if the invariant is proven by the caller; otherwise report (CAREFUL or RISKY). At a trust boundary (user input, external API, I/O) the guard stays unless an adversarial test fails without it |
| Broad catch | `except Exception`, bare `except`, empty `catch {}`, `catch (e) { log(e) }` that continues | Narrow to the expected error type or re-throw unknown ones (RISKY: changes propagation); a top-level boundary catch-all that logs and re-raises is fine |
| Type laundering | `as any`, `as unknown as T`, widen-then-assert, `# type: ignore` added to silence a real mismatch | Fix the type if trivial (CAREFUL), else report |
| Needless indirection | intermediate variable used once, one-use helper that adds no domain meaning, pass-through wrapper | Inline (SAFE or CAREFUL) |
| Needless existence | whole unit that is speculative, already provided by an existing helper, the stdlib, the platform or an installed dependency | Run the deletion ladder (SKILL.md step 4); delete or swap only with the behavior lock in place |
| Unowned compatibility code | shim, alias, retry, fallback branch with no named shipped contract and no removal plan | Report (RISKY): a person decides |
| Style conflict | naming, control flow, imports, formatting that differ from the surrounding file | Align to the file (CAREFUL), subject to the local-convention rule below |

Never make a functional edit in this pass. If a cleanup could change behavior, leave it and report it.

## Local convention rule (style conflicts)

Decide the local convention from the surrounding module, not from taste:
- A minority style under 5% and under 10 occurrences: the majority wins, align the new code.
- A balanced split: do not "fix" either side; report it to the user.
- Public names (exports, API routes, DB columns, config keys) are contracts, never restyled.

## Report pass: five axes (no edits)

1. **Failure modes**: what happens on timeout, disk full, permission denied, null input? Does the catch name specific errors or swallow everything? Are streams, connections and temp files released on failure?
2. **Orphans**: temp files, listeners, intervals, subscriptions, connections created without a matching close, dispose or removal (a listener added without removal in cleanup).
3. **Edge cases**: empty array or string, null, multi-megabyte input, unicode, concurrent calls. Generated code almost always assumes the happy path.
4. **Invented dependencies and APIs**: does every import resolve? Is the package in the manifest? Does the installed version really export that function or method? Quick checks: Node `npm ls <pkg>` and the package's `.d.ts` or source under `node_modules/<pkg>`; Python `python3 -c "import importlib.util as u; print(u.find_spec('<mod>'))"` and `python3 -c "import <mod>; print(hasattr(<mod>, '<name>'))"`; other stacks: the installed package's own source or type files. A method that "sounds right" but is absent is a finding.
5. **Architectural drift**: error-handling style, utilities and file layout differ from the project's established ones; a helper reimplemented that exists elsewhere in the codebase (name where).

### Red flags (report at the top)

- `catch (e) {}`, or a catch that only logs and continues
- resource opened with no `finally` or equivalent
- `// TODO: handle error`
- import path that does not exist in the project
- timeout set but nothing aborted or cleaned up on expiry
- connection or handle never returned to its pool

### Finding format (one line each)

`file:line -> problem -> cost (what is wasted, duplicated or harder to maintain) -> suggestion | confidence: high/medium/low | tier: SAFE/CAREFUL/RISKY`

A finding that cannot state its cost is a nit: drop it. Before proposing to delete a pre-existing line, run `git blame -L <n>,<n> <file>` and read the commit: if the reason cannot be determined, confidence is low.

## Risk tiers

| Tier | Meaning | Examples | Action |
|---|---|---|---|
| SAFE | Proven not to affect behavior | unused import, commented-out code, narrative comment, pass-through wrapper, redundant assertion | Apply |
| CAREFUL | Same semantics, needs verification | rename a local, flatten a nested conditional, inline a one-use helper, extract a helper | Apply one file at a time, run targeted checks after each |
| RISKY | May change behavior or a public contract | removing a catch, changing error propagation, public rename, retry or fallback removal, lifecycle or concurrency change | Report only |

Apply SAFE first, then trivial CAREFUL, never RISKY. Revert any fix that breaks a check.

## Balance (do not over-simplify)

- No nested ternaries as a "simplification"; prefer if/else or switch for several conditions.
- Do not delete an abstraction that organizes the code or that has a second caller.
- Do not trade clarity for fewer lines (dense one-liners).
- Do not combine concerns into one function to save lines.
- Document only changes that affect understanding.

## Ownership of neighbors

Public contracts and compatibility shims that look like band-aids may be deliberate (staged migration, vendored-code isolation). Check `git blame` and surrounding comments; if intent is unclear, mark confidence low and report.
