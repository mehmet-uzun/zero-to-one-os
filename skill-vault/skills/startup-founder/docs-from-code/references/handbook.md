# Long-form architecture handbook

A handbook captures both the what and the why of a system for onboarding, architecture review and long-term maintenance. It runs from a one-page summary down to component detail, with progressive disclosure.

## Scope by project size

Pick the smallest set that serves the reader:

| Project size | Documentation set |
|---|---|
| Single file or script | inline comments and a usage header |
| Small library | README with API reference |
| Medium project | README, API docs, examples |
| Large project | README, architecture handbook, API reference, contributing guide, changelog |

## Process

1. **Discovery**: structure and dependencies, key components and their relationships, design patterns and architectural decisions, data flows and integration points.
2. **Structuring**: chapter and section hierarchy, progressive disclosure of complexity, planned diagrams, one consistent set of terms (a glossary when the domain needs one).
3. **Writing**: executive summary first, then from high-level architecture to implementation detail, with the rationale for each design decision and code examples from the actual codebase.

## Skeleton

```markdown
# <System> handbook

## Executive summary
<One page for stakeholders: what the system does, its boundaries, key risks.>

## Reading paths
- New developer: <sections in order>
- Architect or reviewer: <sections>
- Operations: <sections>

## Architecture overview
<System boundaries, key components, interactions; a context diagram.>

## Design decisions
### <Decision>
- Context: <the situation>
- Decision: <what was chosen>
- Rationale: <why>
- Trade-offs: <what was given up>

## Core components
### <Component>
- Purpose, location (`path/`), dependencies, public interface, failure behavior.

## Data model
<Schemas, ownership, data flow.>

## Integration points
<APIs, events, queues, files, CLI entry points, scheduled jobs; each with its contract.>

## Deployment architecture
<Infrastructure, environments, configuration.>

## Performance characteristics
<Known bottlenecks, optimizations, measured numbers with their source.>

## Security model
<Authentication, authorization, data protection, trust boundaries.>

## Troubleshooting and pitfalls

## Appendices
<Glossary, references, detailed specifications.>
```

## Rules

- **Interface first.** Lead each part with its public surface: APIs, events, queues, files, CLI entry points, scheduled jobs.
- **Flow orientation.** Summarize key request, event and data flows from ingress to egress.
- **Failure modes at the boundary.** Record observable failures (HTTP codes, rejected or dead-lettered messages, retry policy), not stack traces.
- **Materiality test.** If removing a detail would not change a consumer contract, an integration boundary, reliability behavior or security posture, leave it out. Internal helpers, field-level transformations and ORM mappings stay out unless asked for.
- **Code references as `path:line`** so every claim can be checked.
- **Current state, linked history.** Describe how the system works now; link history (ADRs, postmortems, commits) rather than narrating it.
- **Explain the why** behind each decision and give the reader a mental model, not a file listing.
- **No speculation.** Unknown endpoints, schemas, metrics or config values are marked `TBD`. After the pass, emit one consolidated "Information requested" list, stop, and wait for answers. Repeat passes until no `TBD` remains or the user stops.
- **Diagrams** follow [diagrams.md](diagrams.md); break large diagrams into smaller ones placed next to the text they explain.
