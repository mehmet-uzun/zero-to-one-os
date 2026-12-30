---
name: system-design
description: "Designing a new system or major subsystem target architecture: pattern choice (modular monolith, services, event-driven, CQRS, saga), NFRs, scale, RPO/RTO, failure modes, C4. Sistem tasarımı, hedef mimari, monolit mi mikroservis mi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# System Design

Design the target architecture of a new system or a major subsystem by pinning context first, choosing the simplest pattern that survives the stated numbers, and proving each component's failure behavior. Simplicity is the default; complexity must be earned with evidence. Requirements drive architecture, trade-offs inform decisions, ADRs capture the rationale.

## When to use

- Greenfield system, new major subsystem, or a target architecture for a migration.
- Choosing between modular monolith, services, event-driven, CQRS, saga, serverless.
- Writing NFRs (scale, latency, availability, RPO/RTO) and mapping failure modes.
- Producing C4 context and container diagrams for a design review.

## When not to use

- Deciding whether a small change to an existing system should exist at all: use `change-necessity-gate`.
- Writing down a decision that is already made: use `architecture-decision-records`.
- Library-level choices (ORM, test runner) or a single-class refactor.
- Operating or tuning a deployed system: use the performance and observability methods instead.

## Reading rule

Read only what the request needs. This file is the spine; load a reference when its trigger fires.

| Reference | Read when |
|---|---|
| [references/yapi-desenleri.md](references/yapi-desenleri.md) | Layered/clean/hexagonal structure, DDD tactics, composition root, strangler migration, dependency-cycle trouble |
| [references/dagitik-desenler.md](references/dagitik-desenler.md) | Events, schema evolution, snapshots, DLQ, saga, CQRS read models, service decomposition, resilience, team topology |
| [references/performans-tazelik.md](references/performans-tazelik.md) | Latency, freshness, queue depth, hot-path work |
| [references/senaryolar.md](references/senaryolar.md) | Comparing options under load, growth, failure and evolution scenarios |
| [references/c4.md](references/c4.md) | Drawing C4 diagrams, Mermaid syntax, diagram mistakes |
| [references/siralama-hatti.md](references/siralama-hatti.md) | Any "best K items for a (user, context)" problem: feeds, rerankers, triage |
| [references/ogrenen-bilesen.md](references/ogrenen-bilesen.md) | Adding a learned (ML) component to a codebase that has none |
| [references/arketip-kartlari.md](references/arketip-kartlari.md) | Every new product on the architectural path: archetype quality defaults |

## Steps

### 1. Pin the context with forcing questions

Ask one question per turn. For each, give a recommendation, the canon it rests on, and a kill criterion (the answer that would change the design). Do not recommend a pattern or data store before Q1 is answered with numbers.

1. Read/write ratio and one-year p99 request rate. Two numbers grounded in evidence, not vibes. Kill criterion: no numbers means every later choice is a guess; run a spike or measure first.
2. Tenancy: single tenant, shared multi-tenant, isolated per tenant. Kill criterion: a regulator or customer contract that demands isolation overrides cost preferences.
3. Sync or async: which user-visible paths must answer inside the request, which can finish later.
4. Data sensitivity: public, internal, personal data, regulated. Kill criterion: regulated data fixes region, encryption and audit choices before pattern choice.
5. Pattern candidates: modular monolith by default (see step 2).
6. RPO and RTO: how much data loss and downtime the business tolerates. Kill criterion: a disaster-recovery plan that was never exercised counts as no plan.
7. SLO and its named consumer: who is hurt when it is missed. No SLO, no design sign-off.

Also record: team size and skills, time horizon, budget, build-vs-buy constraints. If a parent task already answered some questions, accept them and skip those.

### 2. Gate every pattern with three questions

For each candidate pattern (services, event bus, CQRS, saga, cache layer, search engine):

1. Which concrete problem, with a number, does it solve?
2. What is the simpler alternative, and why does it fail at that number?
3. Can it wait until the number is real (reversible later)?

Decision tree, default modular monolith:

| Signal (evidence required) | Move |
|---|---|
| Team under about 15, one deploy cadence, shared data | Modular monolith with enforced module boundaries |
| A module has a different scaling profile, release cadence or failure isolation need, backed by data | Extract that one module as a service (strangler) |
| Independent teams, bounded contexts that rarely share transactions, a platform team exists | Services per bounded context |
| Work that can finish after the request, bursty load, retries needed | Queue plus workers; add event streaming only when a second consumer team exists |
| Read model needs a different shape or scale than the write model, with a stated staleness budget | CQRS read model; otherwise a view or index |
| Business transaction spans services and 2PC is unavailable | Saga with compensation |
| Audit trail or temporal queries are first-class requirements | Event sourcing, for that aggregate only |

Module boundaries come from the bounded contexts that `domain-modeling` maps (its context map); do not draw them from folder names, layers or guesses.

VALIDATE gates before accepting a pattern: the problem is measured, the team can operate it, the simpler option was tried or rejected with numbers, the failure modes are written down (step 4), and there is a re-evaluation trigger (a metric and threshold at which the choice is reopened).

Hard defaults: boring technology for core infrastructure; managed services over self-hosted when the team is small; authentication and payments are bought, not built; a cache is a patch on a root cause, not an architecture; vertical scaling before horizontal; the database is the hardest thing to scale or change, plan it early.

### 3. Separate MVP from target when complexity is high

If the target architecture is complex, draw two versions:

1. Phase 1 (MVP): core components only, simplified integrations, labeled "Phase 1".
2. Target: full integration landscape, scalability and resilience features, labeled "Target".
3. Migration path: the ordered, reversible steps from one to the other and the trigger metric for each step.

Prefer reversible decisions. Name the two or three irreversible ones (data model, public contract, vendor lock-in, tenancy model) and spend the analysis there.

### 4. Walk the data flow and the failure modes

1. Draw the data flow, not a box diagram: where a piece of data is born, transformed, stored and read.
2. For every component ask "what happens when this fails?". Write the answer: detection, user-visible effect, degraded mode, recovery, data-loss window versus RPO.
3. Shrink the blast radius: bulkheads, per-tenant limits, timeouts on every remote call, circuit breakers, idempotent retries with backoff.
4. Asynchronous over synchronous where the user does not wait, but only with a dead-letter and replay story.
5. Per diagram, record: overview, relationships, design decision, NFR notes (scalability, performance, security, reliability, maintainability), trade-offs, risks and mitigations.

### 5. Draw for the audience

C4 context and container diagrams are enough for most teams. Add component diagrams only where they add value, a deployment diagram for production topology. Executives get context only; product managers context plus container; architects add key components; DevOps container plus deployment. Keep each diagram under about 20 elements. Details and syntax: [references/c4.md](references/c4.md).

### 6. Hand off

- Each irreversible or hard-to-reverse decision goes to `architecture-decision-records` (decision, options, cost, re-evaluation trigger).
- Ask for an independent critique of the design from a separate reviewer context before committing to build. The reviewer should receive the NFRs, diagrams and failure table, not your reasoning.
- If a parent task needs a short result, return at most about 200 words: matched pattern, three SLO targets, three decisions needing owners, next skill to run.

## Output

A design note containing: context answers (step 1), pattern decision table with gates (step 2), MVP and target diagrams with migration path (step 3), failure-mode table (step 4), NFR table with numbers, risks, open questions, ADR candidates. If the user asked for a file, write `docs/ARCHITECTURE.md` for a product repository or `docs/architecture/<system>.md` for a subsystem; otherwise answer in chat. Do not generate implementation code in the design phase.

### ARCHITECTURE.md skeleton

Order the note so a reader can check the design against its rules before reading the mechanics. Product-type defaults stay in the archetype card (item 4); the skeleton has no conditional blocks:

1. Invariants: 5 to 10 short statements that must always hold (for example "every key has at most one admitted writer", "derived data is an accelerator, never the source of truth", "memory and local disk are disposable: losing them costs latency, not data"). Every later section must be consistent with them.
2. Module map: one row per module with its path and responsibility; a module is a build unit (a package, project or target that builds and tests on its own).
3. Allowed dependency direction: which module may depend on which, and a link to the fitness config that enforces it; the rule itself lives only in that config.
4. Driving attributes (1-3): taken from [references/arketip-kartlari.md](references/arketip-kartlari.md); each row carries a domain reason and `Fitness: <command>` or `not measurable: <reason>`.
5. Trust boundaries: one fixed row naming where untrusted input or another principal crosses into the system, or `trust boundary unchanged: <reason>`; it does not count toward the limit of 3.
6. Topology: components and what state each holds; mark which state is durable and which is disposable.
7. Event and behavior table (failure semantics), one row per event, naming the observable behavior, not the intent:

| Event | Behavior |
|---|---|
| Node restart | Durable state remains; caches warm again |
| Async worker outage | Reads use the last good derived data plus the recent tail, or fall back to the canonical path |
| Budget exceeded | Fail explicitly; never return partial data unmarked |

8. Authority boundaries: a table "concern, authority" that names exactly one source of truth per concern (durable records, visible state of a read, write admission, final split-writer protection, routing membership, current version pointer, caches). Two authorities for one concern is a design bug. Derived data is never written back to the canonical store; it is rebuildable and only accelerates.
9. NFR table: one row per number; `check` is the command or test that proves it (or `not measurable: <reason>`), `AD-n` the ADR that set it (or `-`):

| NFR | Target | `check` | `AD-n` |
|---|---|---|---|
| Read latency p99 | <= 200 ms at 500 req/s | `k6 run load/read.js` | AD-3 |

10. Code map (when the system exists): area, primary files, so the note stays navigable.

## Verification

Before finalizing, every box must be true:

- [ ] Requirements and constraints are written with numbers, not adjectives
- [ ] Every pattern passed the three questions and has a re-evaluation trigger
- [ ] A simpler alternative was considered for each major choice and rejected with a reason
- [ ] Each component has a "what happens when it fails" row and a blast radius
- [ ] RPO, RTO and SLO are stated and have named owners
- [ ] Team skills match the chosen patterns
- [ ] Irreversible decisions are listed and routed to ADRs
- [ ] Invariants are listed first and each concern has exactly one named authority
- [ ] Diagrams match the audience and each stays under about 20 elements

## Pitfalls

- Recommending a pattern or datastore before the read/write ratio and p99 load are known.
- Microservices without a platform team and clear bounded-context independence; "we need microservices" usually means "we need module boundaries".
- A single "event bus" box that hides which topic connects which services.
- Treating a cache hit rate as proof of scalability while stale data hides behind it.
- Designing only the happy path: no failure table, no replay or compensation story.
- Resume-driven choices: technology picked for the team's CV instead of the problem.
- Analysis paralysis: evaluate at most three candidates and state a recommendation.
- Two sources of truth for one concern, or derived data (index, cache, read model) written back into the canonical store.
- Mixing the decision record into the diagram; diagrams show the outcome, ADRs explain why.
