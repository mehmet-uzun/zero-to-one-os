# ERD with Mermaid

## Source of the schema
Extract from, in order of preference: ORM models, migration files, a live database (introspection queries), or the design in progress. Exclude migration-history tables and framework-internal tables.

## Rules
- Include junction tables; mark PK, FK and UK on columns.
- Show readable types, not engine-specific syntax.
- Label each relationship with its business meaning ("owns", "contains", "assigned to").
- Use crow's foot cardinality; group related tables close together (auth, catalog, orders).
- Split into sub-diagrams past about 20 tables (one per domain area plus one overview with keys only).
- Report: table count, relationship count, where the diagram is saved (for example `docs/erd.md`). Offer DBML if the user prefers dbdiagram-style tooling.

## Example
```
erDiagram
    Organization ||--o{ Project : owns
    User ||--o{ Project : "owns (owner)"
    Project ||--o{ Task : contains
    Task }o--o{ Label : "tagged via TaskLabel"
    Task }o--o{ User : "assigned via TaskAssignment"

    Task {
        bigint id PK
        bigint project_id FK
        string title
        string status
        timestamp due_date
        timestamp deleted_at
        int version
    }
    Label {
        bigint id PK
        string name UK
    }
```

Cardinality symbols: `||` exactly one, `o|` zero or one, `}o` zero or many, `}|` one or many.

## Generating from an ORM
Most ORMs have an ERD generator or can export a schema to DBML, which converts to Mermaid. Prefer generating from the source of truth over drawing by hand, and regenerate whenever a migration changes the schema.
