---
name: module-interface-design
description: "Shaping in-process module interfaces: deep vs shallow modules, where to put a seam, ports and adapters, deletion test, reshaping for testability, design it twice. Türkçe: modül arayüzü, derin modül, seam, soyutlama gerekli mi. Not an HTTP API contract."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Module Interface Design

Design deep modules: a lot of behaviour behind a small interface, placed at a clean seam, testable through that interface. The aim is leverage for callers, locality for maintainers and testability for everyone.

## When to use

- Designing or reshaping the interface of a function, class, package or slice.
- Deciding whether an abstraction, wrapper or layer earns its place, or where a seam belongs.
- Making code easier to test or easier for an agent to navigate.
- Finding simplifications that need a design decision, not a diff-level cleanup.
- Another method needs the shared vocabulary below.

## When not to use

- HTTP/RPC contract design, versioning or schema evolution: use an API design method.
- Database schema modeling or data migrations.
- Deciding whether a proposed durable change should exist at all: use `change-necessity-gate`.
- A single-feature plan in an existing codebase: use the `feature-blueprint-architect` agent.
- Naming and domain language: use `domain-modeling`.

## Glossary

Use these terms exactly. Do not substitute "component", "service", "API" or "boundary"; consistent language is the point.

| Term | Meaning | Avoid |
|---|---|---|
| Module | Anything with an interface and an implementation. Scale-agnostic: function, class, package or a slice spanning tiers. | unit, component, service |
| Interface | Everything a caller must know to use the module correctly: type signature, invariants, ordering constraints, error modes, required configuration, performance characteristics. | API, signature (too narrow) |
| Implementation | The body of code inside a module. | |
| Depth | Leverage at the interface: behaviour a caller or test can exercise per unit of interface to learn. Deep = much behaviour behind a small interface; shallow = interface nearly as complex as the implementation. | |
| Seam | A place where behaviour can be altered without editing in that place; the location where a module's interface lives. Where to put it is a separate decision from what goes behind it. | boundary (collides with bounded context) |
| Adapter | A concrete thing that satisfies an interface at a seam. Names a role, not a substance. | |
| Leverage | What callers get from depth: one implementation pays back across N call sites and M tests. | |
| Locality | What maintainers get from depth: change, bugs, knowledge and verification concentrate in one place. | |

A module has exactly one interface. A seam is where that interface lives. An adapter sits at a seam and satisfies the interface.

## Principles

- Depth is a property of the interface, not the implementation. A deep module may be built from small, mockable parts; they are just not part of its interface. It may have internal seams (private, used by its own tests) besides its external seam.
- Deletion test: imagine deleting the module. If complexity vanishes, it was a pass-through. If complexity reappears across N callers, it was earning its keep.
- The interface is the test surface. If a test must reach past the interface, the module is probably the wrong shape.
- One adapter is a hypothetical seam; two adapters (typically production and test) make a real one. Do not add a seam unless something actually varies across it.
- Do not measure depth as a ratio of implementation lines to interface lines; that rewards padding.

## Steps

1. Scope. If the user named a module or pain point, take it. Otherwise find hot spots (`git log --oneline --name-only` over a recent window, files that keep changing) and weight those first.
2. Read the domain glossary (`GLOSSARY.md`) and decision records (`docs/adr/`) for the area. Name modules with domain words; do not re-litigate recorded decisions unless the friction is real.
3. Look for friction: understanding one concept needs hops through many small modules; interface nearly as complex as the implementation; pure helpers extracted only for tests while the bugs hide in how they are called; tightly coupled modules leaking across seams; code that is untested or hard to test through its interface.
4. Apply the deletion test to each suspect. "Concentrates complexity" is the signal; "just moves it" is not a candidate.
5. Classify the candidate's dependencies and choose the seam and test strategy: see [references/deepening.md](references/deepening.md).
6. Shape the interface. Ask: can I cut methods, simplify parameters, hide more inside? Make the correct call the natural call (see Testability below). To compare shapes, run [references/design-it-twice.md](references/design-it-twice.md).
7. Present each candidate as a card: files, problem, solution in plain words, benefit in terms of leverage and locality, strength (strong, worth exploring, speculative). End with the single candidate you would do first and why. Do not propose interfaces until the user picks a candidate, unless asked.
8. If a candidate is rejected for a load-bearing reason a future reviewer would need, offer to record it (use `architecture-decision-records`) so it is not re-suggested. Skip ephemeral reasons.

## Designing for testability

1. Accept dependencies, do not create them: `processOrder(order, paymentGateway)`, not a function that constructs its own gateway.
2. Return results, do not produce side effects: `calculateDiscount(cart): Discount`, not a function that mutates the cart.
3. Keep the surface small: fewer methods mean fewer tests; fewer parameters mean simpler setup.
4. Make the obvious call correct. If a natural call bypasses a required invariant (a setter that needs a hidden helper, a prop that needs sibling props in the right combination), move the invariant into the seam. Order of preference: make the existing API do the safe thing, narrow the type or schema so bad states cannot be represented, rename or split so the dangerous path is explicit, add a helper only if every natural caller will use it.

## Agent-readable code

An agent navigates by static analysis, so shape modules to be traceable without running them. Apply while reshaping an interface:

1. Explicit mapping over dynamic wiring: a literal table (`TIER_TO_EFFORT: dict[Tier, Effort] = {...}`) instead of runtime registration, monkeypatching or `globals()` lookups.
2. One declared entry point per package: list the public names explicitly (`__all__` in Python, a single barrel or index file elsewhere), so the interface can be read in one place.
3. Typed public signatures: full annotations, literal or enum types for modes, no `**kwargs: Any` passed through to internal configuration. A caller must be able to see the legal parameters from the signature.
4. No side effects at import time: importing only defines symbols. Reading environment variables, creating directories and registering handlers happen inside the function that needs them.
5. Lazy heavy dependencies: the public API layer must not pull in heavy libraries at import; import them inside the function body.
6. Internal imports follow one rule per repo (for example relative imports inside a package, absolute only for third-party), so seams stay greppable.
7. When linking an issue from a commit or PR, use a non-closing phrase (`Refs #123`), not closing keywords (`fixes`, `closes`, `resolves`).

Check: grep the package for `register(`, `globals()`, `setattr(` on foreign modules and top-level `os.environ` or `mkdir` calls; each hit is a candidate to replace with an explicit mapping or move into a function.

## Simplification candidates

Design-level simplification removes a maintained obligation (an API, representation, lifecycle state, configuration path, dependency, test or document), not just lines. Method, questions and accounting are in [references/simplification.md](references/simplification.md). Summary rules:

- Success is less total code after the change, not less effort. "More flexible" or "better separated" with more code is a red flag.
- Moving complexity is not simplification.
- Shared-code extraction needs at least two verified first-party callers and must delete more than it adds.
- Rebuild toward the intended end state; delete compatibility paths that have no current caller.

## Verification

- Every candidate states what disappears, what remains, and what capability is given up.
- Callers and tests cross the same seam; no test depends on internals the new interface hides.
- Old shallow-module tests are replaced by tests at the deepened interface (replace, do not layer).
- Terms in the proposal match `GLOSSARY.md` and the vocabulary above; no "service", "component" or "boundary" drift.
- Public signatures are fully typed, the entry point lists its exports, and importing the module has no side effects.
- For simplification: before and after line counts and a grep showing no remaining use of the removed path.

## Pitfalls

- Treating a TypeScript `interface` keyword or a class's public methods as "the interface"; it includes every fact a caller needs.
- Adding a port with a single adapter: indirection, not a seam.
- Exposing internal seams through the interface only because tests use them.
- Extracting pure functions for testability while the real bugs live in the call sites.
- Layering a new abstraction over a shallow one instead of replacing it.
- Dynamic registration or import-time side effects that hide where behaviour comes from; the interface exists but an agent cannot trace it.

## References

- [references/deepening.md](references/deepening.md): dependency categories, seam discipline, replace-don't-layer testing.
- [references/design-it-twice.md](references/design-it-twice.md): parallel alternative interfaces and how to compare them.
- [references/simplification.md](references/simplification.md): finding and proving design-level simplifications.
