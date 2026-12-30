# Lens: simplicity and over-engineering

What in this diff can be deleted or shortened without changing behavior? The best outcome of this review is a shorter diff. Scope is complexity only: correctness bugs, security holes and performance go to their own lenses.

## Format

One line per finding: location, what to cut, what replaces it. Number the findings `1.`, `2.`, ... across the whole report so the user can answer "fix 2 and 5".

```
<N>. <file>:L<line>[-<line>]: <tag> <what>. <replacement>.
```

| Tag | Meaning | Replacement |
|---|---|---|
| `delete:` | Dead code, unused flexibility, speculative feature | Nothing |
| `stdlib:` | Hand-rolled thing the standard library ships | Name the function |
| `native:` | Dependency or code doing what the platform already does | Name the feature |
| `reuse:` | Equivalent helper, util or pattern already in this repo | Name the existing path; delete the copy and import it |
| `yagni:` | Abstraction with one implementation, config nobody sets, layer with one caller | Inline it until a second user exists |
| `shrink:` | Same logic, fewer lines | Show the shorter form |

Examples:

```
1. validators.py:L12-38: stdlib: 27-line email validator class. "@" in email, 1 line; real validation is the confirmation mail.
2. dates.ts:L4: native: date library imported for one format call. Intl.DateTimeFormat, 0 deps.
3. text.ts:L18-29: reuse: slugify helper duplicates the one in src/lib/slug.ts. Delete it and import the existing one.
4. repo.py:L88: yagni: AbstractRepository with one implementation. Inline it until a second one exists.
5. client.py:L52-71: delete: retry wrapper around an idempotent local call. Nothing replaces it.
6. build.py:L30-44: shrink: manual loop builds a dict. dict(zip(keys, values)), 1 line.
```

Not: "This class might be more complex than necessary, have you considered whether all these rules are needed?"

End with the only metric: `net: -<N> lines possible.` If there is nothing to cut: `Lean already.` and stop.

## The review ladder

For each new piece of code, stop at the first rung that holds and report it:

1. Does this need to exist at all? (yagni, delete)
2. Does it already exist in this codebase? Reuse the helper, util or pattern that is already here.
3. Does the standard library do it?
4. Does a native platform feature cover it?
5. Does an already-installed dependency solve it?
6. Can it be one line?
7. Only then: is what was written the minimum that works?

When two standard approaches are the same size, the edge-case-correct one wins: less code, not a flimsier algorithm.

## Slop to flag

- **Comment slop:** obvious comments, comments defending awkward code, comments narrating the edit.
- **Helper slop:** tiny wrappers that add no meaning; helper files created only to make one function look shorter; re-exports of things already exported.
- **Type slop:** exported one-off types, custom result shapes, annotations where inference is clearer, types that paper over awkward code.
- **Memo and callback slop:** memoization added without a measured or structural reason.
- **Effect slop:** effects that mirror props or state, reset derived state, or react to events after the fact instead of handling them in the event handler.
- **Compatibility cruft:** branches that preserve accidental old behavior instead of the coherent end state; validation or fallbacks for values no supported caller can produce.
- **Diff churn:** comment-only or whitespace-only hunks, style drift from the file's conventions, drive-by refactors and renames unrelated to the task.
- **Per-caller patches:** the same guard added at several call sites where fixing the shared function once is a smaller diff.

## Not bloat (never flag)

- One small runnable check for non-trivial logic (an assert-based self-check or a single test).
- Input validation at a real trust boundary.
- Error handling that prevents data loss.
- Security and accessibility code.
- Calibration that real hardware or environments need.
- A comment marking a deliberate shortcut with its ceiling and upgrade path.
- Anything the user explicitly asked for.

This lens lists cuts; it does not apply them.
