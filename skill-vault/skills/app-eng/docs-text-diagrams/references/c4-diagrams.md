# C4 architecture diagrams

The C4 model shows a system at four zoom levels. Pick the level by reader:

| Level | Shows | Reader |
|---|---|---|
| 1. System context | The system, its users, and the external systems it talks to | Everyone, stakeholders |
| 2. Container | Deployable units inside the system: apps, services, databases, queues | Architects, the whole team |
| 3. Component | Internal building blocks of one container | Developers of that container |
| 4. Code | Classes and interfaces | Use a class diagram ([class-diagrams.md](class-diagrams.md)) |

Mermaid's C4 support (`C4Context`, `C4Container`, `C4Component`, `C4Dynamic`, `C4Deployment`) is marked experimental: the layout is automatic and crowded diagrams overlap. Keep each view under about 12 elements. If the target renderer lacks C4 support, draw the same view as a `flowchart` with `subgraph` boundaries, or as PlantUML with the C4 standard library ([plantuml.md](plantuml.md)).

## Elements

| Element | Use |
|---|---|
| `Person(alias, "Label", "Description")` / `Person_Ext(...)` | A user role, internal or external |
| `System(...)` / `System_Ext(...)` | Your system / someone else's |
| `SystemDb(...)`, `SystemQueue(...)` (+ `_Ext`) | Data store or queue at system level |
| `Container(alias, "Label", "Technology", "Description")` | Deployable unit |
| `ContainerDb(...)`, `ContainerQueue(...)` (+ `_Ext`) | Database or queue container |
| `Component(alias, "Label", "Technology", "Description")` | Building block inside a container |
| `System_Boundary(alias, "Label") { ... }` / `Container_Boundary(...) { ... }` / `Enterprise_Boundary(...) { ... }` | Grouping |
| `Rel(from, to, "Label", "Technology")` / `BiRel(...)` | Relationship |
| `UpdateRelStyle(from, to, $offsetX="…", $offsetY="…")` | Nudge a crowded label |

## Level 1: system context

```mermaid
C4Context
    title System context: online store

    Person(customer, "Customer", "Buys products online")
    Person(admin, "Store admin", "Manages catalog and orders")
    System(store, "Online store", "Catalog, cart, checkout, order tracking")
    System_Ext(payments, "Payment provider", "Card and wallet payments")
    System_Ext(mail, "Email service", "Transactional email")

    Rel(customer, store, "Browses and orders", "HTTPS")
    Rel(admin, store, "Manages", "HTTPS")
    Rel(store, payments, "Charges cards", "HTTPS/REST")
    Rel(store, mail, "Sends confirmations", "SMTP")
```

## Level 2: container

```mermaid
C4Container
    title Container view: online store

    Person(customer, "Customer")
    System_Ext(payments, "Payment provider")

    Container_Boundary(store, "Online store") {
        Container(web, "Web app", "React", "Storefront UI")
        Container(api, "API", "Node.js", "Catalog, cart and order endpoints")
        Container(worker, "Order worker", "Python", "Fulfilment and notifications")
        ContainerDb(db, "Database", "PostgreSQL", "Orders, customers, catalog")
        ContainerQueue(queue, "Queue", "RabbitMQ", "Order events")
    }

    Rel(customer, web, "Uses", "HTTPS")
    Rel(web, api, "Calls", "JSON/HTTPS")
    Rel(api, db, "Reads and writes", "SQL")
    Rel(api, payments, "Charges", "HTTPS/REST")
    Rel(api, queue, "Publishes OrderPlaced", "AMQP")
    Rel(worker, queue, "Consumes", "AMQP")
```

## Level 3: component

```mermaid
C4Component
    title Components: API container

    Container(web, "Web app", "React")
    ContainerDb(db, "Database", "PostgreSQL")
    System_Ext(payments, "Payment provider")

    Container_Boundary(api, "API") {
        Component(routes, "Routes", "HTTP router", "Endpoints and validation")
        Component(orders, "Order service", "Domain service", "Order rules and state changes")
        Component(repo, "Order repository", "Data access", "Persistence")
        Component(payclient, "Payment client", "REST client", "Provider integration")
    }

    Rel(web, routes, "Calls", "HTTPS")
    Rel(routes, orders, "Delegates to")
    Rel(orders, repo, "Persists through")
    Rel(orders, payclient, "Charges through")
    Rel(repo, db, "Reads and writes", "SQL")
    Rel(payclient, payments, "Calls", "HTTPS/REST")
```

Every element referenced in a `Rel` must be declared in the same diagram.

## Rules

- One system per context diagram; one container per component diagram.
- Same names and aliases across all levels, matching the codebase and deployment config.
- Technology on containers and components; protocol on relationships at container level and below.
- External systems always with the `_Ext` variant, so ownership is visible.
- Show the relationships that explain the view, not every call.
