# Lens: type design

Do the new or changed types make invalid states hard or impossible to represent, and is that worth its complexity here? Review every type the diff adds or changes.

## Steps

1. **Identify the invariants,** explicit and implicit: data consistency rules, valid state transitions, relationships between fields, business rules encoded in the type, preconditions and postconditions.
2. **Rate four axes, 1-10 each,** with a one-line justification:

| Axis | Questions |
|---|---|
| Encapsulation | Are internals hidden? Can the invariants be broken from outside? Are access modifiers right? Is the interface minimal and complete? |
| Invariant expression | Are invariants visible in the structure? Enforced at compile time where possible? Self-documenting? Are constraints obvious from the definition? |
| Invariant usefulness | Do the invariants prevent real bugs? Match the business rules? Make the code easier to reason about? Neither too strict nor too loose? |
| Invariant enforcement | Checked at construction? Every mutation point guarded? Impossible to create an invalid instance? Runtime checks where compile-time ones are not possible? |

3. **List concerns and improvements,** weighing each improvement's complexity cost, breaking-change cost and fit with the codebase's conventions and skill level. A simpler type with fewer guarantees can be the better choice.

## Principles

- Make illegal states unrepresentable: prefer compile-time guarantees over runtime checks when feasible.
- Validate at construction boundaries (smart constructors, factory functions); after that, trust the type.
- Immutability simplifies invariants.
- Clarity over cleverness; do not add type machinery the codebase does not use elsewhere.

## Anti-patterns

- **Boolean flag soup:** `isLoading`, `isError`, `hasData` as separate fields allow impossible combinations. Use a sealed type, tagged union or the framework's async-state type.
- **Primitive obsession:** a raw `string` or `int` for an id, email, money amount or unit. A small dedicated type (single-case union, newtype, value object, branded type) prevents mix-ups.
- **Catch-all match on a business enum or union** (`_ =>`, `default:`, `else`) that silently absorbs new variants. Prefer exhaustive matching (`@unknown default` in Swift).
- Anemic models with no behavior where behavior would protect invariants.
- Types that expose mutable internals (public mutable collections, setters for derived fields).
- Invariants enforced only by documentation.
- Inconsistent enforcement across mutation methods.
- Types that rely on outside code to stay valid.
- Types with too many responsibilities.
- Optional fields that are required in some states and forbidden in others: a sign that a union of states is wanted.

## Output per type

```
## Type: <TypeName>  (<path>:<line>)
Invariants: <list>
Ratings: encapsulation <n>/10, expression <n>/10, usefulness <n>/10, enforcement <n>/10 (one-line reason each)
Strengths: <what to keep>
Concerns: <specific issues>
Improvements: <concrete, proportionate changes>
```
