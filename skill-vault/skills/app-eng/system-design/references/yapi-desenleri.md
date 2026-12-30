# Structural patterns

Layered, clean, hexagonal and DDD tactics, plus symptom-driven troubleshooting and slice-by-slice migration. Pick the lightest structure that keeps business rules testable without infrastructure.

## Core idea

Dependencies point inward. Business rules know nothing about frameworks, databases, transport or delivery mechanisms. Every boundary is crossed through an abstract interface (a port) that the inner layer owns.

| Layer | Holds | May import |
|---|---|---|
| Domain | Entities, value objects, domain rules, domain events | Nothing external |
| Application (use cases) | Orchestration of one use case, input and output DTOs, port interfaces | Domain, ports |
| Adapters | Inbound (HTTP, CLI, queue consumer), outbound (repository, gateway, SDK wrapper) | Application, domain |
| Composition root | The single place where concrete adapters are bound to use cases | Everything |

Outbound ports usually live in the application layer; they model capabilities (`save order`, `authorize payment`, `now`), not technologies.

## Hexagonal in six steps

1. Model one use case with a clear input and output type. Keep `req`, `res`, GraphQL context and job wrappers outside it.
2. Define outbound ports first: persistence, external calls, cross-cutting (logger, clock, id generator).
3. Implement the use case as pure orchestration: ports in through the constructor, plain data out, application invariants checked here.
4. Build adapters at the edge. Inbound adapters convert protocol input to use-case input. Outbound adapters map application contracts to concrete APIs. All mapping stays in adapters.
5. Wire everything in one composition root. No hidden global singletons and no service locator.
6. Test per boundary: use cases with fakes, adapters with real infrastructure, a few end-to-end flows through the inbound adapter.

Suggested feature-first layout:

```text
features/<feature>/
  domain/            entities, value objects, policies
  application/
    ports/inbound/   use-case interfaces
    ports/outbound/  repository and gateway interfaces
    use-cases/
  adapters/
    inbound/http/
    outbound/<technology>/
  composition/       the wiring module
```

Language mapping: the rules are identical in every ecosystem. In Java and Kotlin the packages are `domain`, `application.port.in/out`, `application.usecase`, `adapter.in/out`; a DI framework is optional and wiring stays out of domain and use-case classes. In Go, small interfaces are owned by the consuming package and wiring happens in `cmd/<app>/main.go` with explicit constructors. In TypeScript, ports are interfaces or types and wiring is an explicit factory module.

## Contract tests per port

Define a shared contract suite at port level and run it against every adapter implementation (real database adapter and in-memory fake). A fake that passes the same suite as the real adapter is trustworthy; one that does not is a lie in your unit tests.

## DDD tactics, short form

- Strategic: bounded contexts isolate one coherent model per subdomain; context maps state how contexts relate (anti-corruption layer, shared kernel, open host service); ubiquitous language means code terms equal domain-expert terms.
- Tactical: entities (stable identity), value objects (immutable, validated at construction so an invalid `Email` cannot exist), aggregates (consistency boundary, only the root is reachable), repositories (persist and rebuild aggregates), domain events (facts for cross-aggregate coordination).
- Aggregate design: hold references to other aggregates by id, not by object; keep aggregates small; one transaction changes one aggregate.

## Symptom-driven troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| A use-case test needs a running database | Persistence leaked into the use case | Put every database call behind a repository port; inject an in-memory fake in tests; the constructor takes the abstract port |
| Circular imports between use cases and adapters | A use case imports a concrete adapter | Enforce the rule: use cases import only domain and ports, never adapters or infrastructure; check with an import-graph tool in CI |
| ORM or validation-framework decorators on domain entities | Entity is no longer pure | Create a separate persistence model in the adapter and map to and from the entity in the repository |
| Controllers keep growing | Logic in the delivery layer | A controller does three things: parse the request, call a use case, map the response; move the rest into a use case |
| Value objects fail deep inside business logic | Invariants validated too late | Validate in the constructor so bad data fails at the boundary |
| The `Order` context imports `User` entities from `Identity` | Context bleed | Add an anti-corruption layer; `Order` keeps its own lightweight `CustomerId` and reaches `Identity` through an explicit interface |
| Adapters call each other directly | Missing use-case boundary | Route through a use case and port; adapters never know each other |
| Use cases return raw database rows | Missing mapping | Map to domain or application types at the adapter |

Anti-patterns to avoid: domain entities importing ORM, web or SDK types; use cases reading request or queue metadata; wiring spread across files with global singletons; infrastructure errors leaking across boundaries (translate them to application errors).

## Migrating an existing system slice by slice

1. Pick one vertical slice (one endpoint or job) with frequent change pain and low blast radius.
2. Add characterization tests that pin current behavior; keep them until the new boundary is stable.
3. Extract a use-case boundary with explicit input and output types.
4. Wrap existing infrastructure calls in outbound ports (facade first: put the legacy service behind a port before replacing internals).
5. Move orchestration out of controllers and services into the use case; keep the old adapters, now delegating to it.
6. Freeze the composition root early so new dependencies do not leak into domain or use-case layers.
7. Give each migrated slice a reversible routing toggle (route switch or flag) until production behavior is verified.
8. Repeat per slice. No big-bang rewrites.

## Modernization strategies

Strangler (route one capability at a time to the new implementation), branch by abstraction (introduce an interface, build the new implementation behind it, switch, delete the old), parallel run (both run, compare outputs), event interception (capture legacy events and feed the new system), asset capture (extract valuable legacy assets into the new system). Evolutionary architecture favors reversibility: fitness functions that run in CI, small incremental changes, continuous validation.

## Architecture review checklist

Patterns appropriate and justified; scalability requirements met; technology choices justified against team skills, maturity, cost and migration complexity; integration patterns sound (timeouts, retries, circuit breakers, transactions); security architecture (authentication, authorization, encryption, secrets, audit logging); performance architecture adequate; technical debt visible and prioritized; evolution path documented.
