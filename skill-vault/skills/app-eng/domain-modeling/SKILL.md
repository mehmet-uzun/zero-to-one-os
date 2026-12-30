---
name: domain-modeling
description: "Sharpening domain language in a session: challenge terms against GLOSSARY.md, resolve ambiguous or code-contradicting concepts, map bounded contexts. Türkçe: alan modeli, ortak dil, sözlük, sınırlı bağlam, adlandırma. Not a DB schema."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Domain Modeling

Actively build and sharpen the project's domain model while designing: challenge terms, invent edge-case scenarios, and write the glossary down the moment a term is resolved. Merely reading `GLOSSARY.md` for vocabulary is a one-line habit any method can do; this method is for when the model is being changed.

## When to use

- A discussion uses vague, overloaded or conflicting terms ("account", "order", "cancellation").
- Writing or editing a `GLOSSARY.md`, or splitting a repo into contexts (`GLOSSARY-MAP.md`).
- A user's description of how something works may contradict the code.
- Naming a new concept, module or event after domain language.

## When not to use

- Database schema or table design: use a schema design method.
- Module interface shape and seams: use `module-interface-design`.
- Recording a decision: use `architecture-decision-records` (this method hands off to it, see below).
- General programming vocabulary (timeouts, error types); it does not belong in a glossary.

## File structure

Most repos have one context: a root `GLOSSARY.md` and, if decisions are recorded, `docs/adr/`.

```
/
├── GLOSSARY.md
├── docs/adr/
└── src/
```

If `GLOSSARY-MAP.md` exists at the root, the repo has several contexts. The map lists each context, where it lives and how contexts relate; each context has its own `GLOSSARY.md` (and optionally its own `docs/adr/`, while `docs/adr/` at the root holds system-wide decisions).

Create files lazily: the first `GLOSSARY.md` when the first term is resolved. If the topic could belong to several contexts and it is unclear which, ask. Formats and context relationships: [references/glossary-format.md](references/glossary-format.md).

## Steps

1. Identify the context for the current topic (single glossary, or pick from the map).
2. Challenge against the glossary. When a term conflicts with `GLOSSARY.md`, say so at once: "The glossary defines 'cancellation' as X, but you seem to mean Y. Which is it?"
3. Sharpen fuzzy language. Propose one canonical term for a vague or overloaded one: "You say 'account': the Customer or the User? They are different things."
4. Stress-test with concrete scenarios. Invent edge cases that force precise boundaries between concepts (partial cancellation, a user in two organizations, an event arriving twice).
5. Cross-reference with code. When the user states how something works, check the code. Surface contradictions: "The code cancels whole Orders, but you said partial cancellation is possible. Which is right?"
6. Update `GLOSSARY.md` inline as each term resolves; do not batch. Entry rules are in the format reference.
7. Across contexts, record each relationship type in `GLOSSARY-MAP.md`. If one context imports another's entities directly, propose an anti-corruption layer: the importing context holds its own lightweight identity value object and calls the other through an explicit interface.
8. Offer a decision record only when all three hold: hard to reverse, surprising without context, and the result of a real trade-off. Then hand off to `architecture-decision-records`; do not write the ADR here.

## Optional discovery outline

For a new or unmapped domain, work in this order, stopping when the user has enough: glossary (nouns, verbs and rules extracted from requirements), context map (groups of related concepts, boundaries, relationship types), invariants per context (rules that must always hold), domain events (name them in past tense: `OrderPlaced`, not `PlaceOrder`). Read the code first with Read, Grep and Glob; propose, do not impose.

## Verification

- Every term added to a glossary is project-specific, defined in one or two sentences, and lists avoided synonyms.
- No implementation detail (fields, tables, libraries, decisions) is in the glossary.
- Each contradiction found between the user's statement, the glossary and the code was raised and resolved or left explicitly open.
- In multi-context repos, every context in `GLOSSARY-MAP.md` has a location and every relationship has a type.

## Pitfalls

- Treating `GLOSSARY.md` as a spec, scratch pad or decision log. It is a glossary and nothing else.
- Batching glossary updates until the end of the session; terms drift meanwhile.
- Adding general programming terms because the project uses them heavily.
- Using "boundary" for both a seam and a bounded context; say bounded context here and seam in interface design.
- Accepting the user's description of the code without checking the code.
- Offering an ADR for every choice; skip easy-to-reverse, unsurprising or alternative-free decisions.
