# Entity relationship diagrams

Database schemas: tables, columns, keys and relationships. Derive them from the real schema or migrations, not from memory.

## Entities and attributes

```mermaid
erDiagram
    CUSTOMER {
        uuid id PK
        varchar email UK "NOT NULL"
        varchar name
        timestamp created_at "DEFAULT now()"
    }
```

- Attribute line: `type name [keys] ["comment"]`.
- Keys: `PK`, `FK`, `UK` only; several keys are comma-separated (`uuid order_id PK, FK`). Anything else (`NOT NULL`, defaults, checks) goes into the quoted comment.
- Entity and attribute names are single identifier-like tokens (`LINE_ITEM`, `created_at`). Put human phrasing in the relationship label, not in names.
- Convention: entity names in uppercase and singular (`ORDER`, not `orders`).

## Relationships

`ENTITY_A <left-cardinality><line><right-cardinality> ENTITY_B : label`

| Marker (left / right) | Meaning |
|---|---|
| `|o` / `o|` | Zero or one |
| `||` / `||` | Exactly one |
| `}o` / `o{` | Zero or more |
| `}|` / `|{` | One or more |

| Line | Meaning |
|---|---|
| `--` | Identifying relationship (solid line): the child's identity includes the parent's key |
| `..` | Non-identifying relationship (dashed line) |

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ LINE_ITEM : contains
    PRODUCT ||..o{ LINE_ITEM : "ordered as"
    EMPLOYEE }o..o| DEPARTMENT : "belongs to"
```

Labels with spaces need double quotes.

## Many-to-many through a junction table

```mermaid
erDiagram
    STUDENT ||--o{ ENROLLMENT : has
    COURSE ||--o{ ENROLLMENT : includes
    STUDENT {
        uuid id PK
        varchar name
    }
    ENROLLMENT {
        uuid student_id PK, FK
        uuid course_id PK, FK
        date enrolled_on
        varchar grade
    }
    COURSE {
        uuid id PK
        varchar title
    }
```

Model the junction table explicitly; a bare `}o--o{` hides the columns that usually matter (dates, grades, roles).

## Example: orders schema

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    CUSTOMER ||--o{ ADDRESS : has
    ORDER ||--|{ LINE_ITEM : contains
    PRODUCT ||..o{ LINE_ITEM : "ordered as"
    PRODUCT }o..|| CATEGORY : "belongs to"
    ORDER ||--o| SHIPMENT : "ships as"
    ORDER ||--|| PAYMENT : "paid by"

    CUSTOMER {
        uuid id PK
        varchar email UK
        varchar name
    }
    ADDRESS {
        uuid id PK
        uuid customer_id FK
        varchar city
        varchar country
    }
    ORDER {
        uuid id PK
        uuid customer_id FK
        decimal total
        varchar status "pending, paid, shipped"
    }
    LINE_ITEM {
        uuid id PK
        uuid order_id FK
        uuid product_id FK
        int quantity
        decimal unit_price
    }
    PRODUCT {
        uuid id PK
        varchar sku UK
        decimal price
        uuid category_id FK
    }
    CATEGORY {
        uuid id PK
        varchar name UK
        uuid parent_id FK "self reference"
    }
    SHIPMENT {
        uuid id PK
        uuid order_id FK
        varchar tracking_number
    }
    PAYMENT {
        uuid id PK
        uuid order_id FK, UK
        decimal amount
        varchar status
    }
```

## Recurring patterns

- **Self reference** (hierarchies): `CATEGORY |o--o{ CATEGORY : "parent of"` plus a nullable `parent_id FK`.
- **Polymorphic owner**: `commentable_type` + `commentable_id` columns and a comment saying which tables they point to; there is no relationship line for it, so say so in the caption.
- **Soft delete**: a nullable `deleted_at` column; mention it in the caption if queries must filter it.
- **History / versions**: `DOCUMENT ||--o{ DOCUMENT_VERSION : has` with `version_number`.

## Checklist

- [ ] Every entity and column exists in the schema or migration you read; nothing invented.
- [ ] Cardinality matches the constraints (nullable FK → zero-or-one / zero-or-more on that side).
- [ ] Identifying (`--`) vs non-identifying (`..`) chosen from the key structure.
- [ ] Keys limited to `PK`, `FK`, `UK`; other constraints in comments.
- [ ] At most about 8 entities per diagram; split by subdomain beyond that.
