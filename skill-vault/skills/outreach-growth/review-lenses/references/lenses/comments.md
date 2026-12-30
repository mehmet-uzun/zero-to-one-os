# Lens: comments

Is every comment and docstring that the diff adds or changes true, useful and likely to stay true? Read each one as a maintainer meeting the code months later without context. This lens is advisory: it reports, it does not edit.

## 1. Factual accuracy (check each claim against the code)

- Documented parameters and return types match the signature.
- The described behavior matches the logic, including the order of operations.
- Referenced functions, types, variables, flags and files exist and are used as described.
- Edge cases the comment says are handled are actually handled.
- Complexity, performance or thread-safety claims hold.
- Examples in docstrings run and produce what they show.

## 2. Completeness

- Non-obvious assumptions and preconditions are stated.
- Side effects that are not obvious from the name are mentioned.
- Important error conditions are described.
- A complex algorithm has its approach explained.
- Business rationale is captured where the code cannot show it.

## 3. Long-term value

- A comment that restates the code ("increment i") should be removed.
- "Why" comments beat "what" comments.
- Comments that narrate the edit history ("changed X to Y", "now uses the new client", "fixed per review") belong in the commit message; flag them.
- References to temporary states or transitional implementations will rot; flag them unless they name an owner and an exit condition.
- A long comment defending awkward code is often a sign the code should be clearer instead.
- A comment that marks a deliberate shortcut and names its ceiling and upgrade path ("global lock: fine below ~100 writes/s; shard by tenant beyond that") is valuable; keep it.

## 4. Misleading elements

- Ambiguous wording with more than one reading.
- Outdated references to renamed or removed code.
- Assumptions that no longer hold.
- `TODO` or `FIXME` that the diff already resolved.

## Output

```
Summary: <scope and overall state>

Critical (factually wrong or misleading):
- <path>:<line> | Issue: <what is wrong> | Suggestion: <corrected text>

Improvements:
- <path>:<line> | Current: <what is lacking> | Suggestion: <better text>

Recommended removals:
- <path>:<line> | Rationale: <why it adds nothing or misleads>
```

Wrong comments are MEDIUM by default; HIGH when a caller would misuse the API by following the comment.
