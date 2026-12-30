# GLOSSARY.md and GLOSSARY-MAP.md Format

## Context glossary

```md
# {Context Name}

{One or two sentences: what this context is and why it exists.}

## Language

**Order**:
A customer's confirmed request to buy one or more items.
_Avoid_: Purchase, transaction

**Invoice**:
A request for payment sent to a customer after delivery.
_Avoid_: Bill, payment request

**Customer**:
A person or organization that places orders.
_Avoid_: Client, buyer, account
```

## Rules

- Be opinionated. When several words name one concept, pick the best and list the others under `_Avoid_`.
- Keep definitions tight: one or two sentences, defining what the thing is, not what it does.
- Include only terms specific to this project's context. General programming concepts do not belong, however heavily used. Before adding a term ask: is this unique to this context?
- Group terms under subheadings when clusters emerge; a flat list is fine for one cohesive area.
- No implementation details, no decisions, no specs.
- Name domain events in the past tense (`ShipmentDispatched`).

## Single versus multiple contexts

Single context: one `GLOSSARY.md` at the root. Multiple contexts: a `GLOSSARY-MAP.md` at the root.

```md
# Glossary Map

## Contexts

- [Ordering](./src/ordering/GLOSSARY.md): receives and tracks customer orders
- [Billing](./src/billing/GLOSSARY.md): generates invoices and processes payments
- [Fulfillment](./src/fulfillment/GLOSSARY.md): manages picking and shipping

## Relationships

- **Ordering -> Fulfillment** (open service, event): Ordering emits `OrderPlaced`; Fulfillment consumes it to start picking.
- **Fulfillment -> Billing** (event): Fulfillment emits `ShipmentDispatched`; Billing creates the invoice.
- **Ordering <-> Billing** (shared core): shared types `CustomerId` and `Money`.
```

Detection: if `GLOSSARY-MAP.md` exists, read it to find contexts; if only a root `GLOSSARY.md` exists, it is a single context; if neither exists, create a root `GLOSSARY.md` when the first term resolves.

## Relationship types

| Type | Meaning | When |
|---|---|---|
| Anti-corruption layer | The downstream context translates the other's model into its own through an adapter, so foreign concepts do not leak in. | Integrating with a legacy or external model, or when a context starts importing another's entities. |
| Shared core | Two contexts jointly own a small shared model (identifiers, money). Changes need agreement from both. | Small, stable concepts used by several contexts. |
| Open service | A context publishes a stable, documented interface that others consume. | Many consumers; the provider sets the contract. |
| Event | Contexts communicate through past-tense domain events instead of direct calls. | Loose coupling, independent deployment. |

Context leakage fix: if the Ordering context imports `User` entities from Identity, introduce an anti-corruption layer. Ordering holds its own lightweight `CustomerId` value object and reaches Identity only through an explicit interface.
