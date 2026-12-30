# PlantUML (optional)

Use PlantUML when the project already renders it (a docs pipeline, a wiki plugin, an existing `.puml` folder), or when a diagram needs UML detail Mermaid does not cover well: deployment and component diagrams with ports, timing diagrams, activity diagrams with swimlanes, or the C4 standard library with automatic legends. Otherwise prefer Mermaid, which more Markdown hosts render natively.

## Shape of a file

Every diagram sits between `@startuml` and `@enduml`. Store it as `docs/diagrams/<name>.puml` (or fenced as ` ```plantuml ` where the host renders it) and commit the source, not only the image.

### Sequence

```plantuml
@startuml
actor User
participant "Web app" as Web
participant "Auth API" as Auth
database "User DB" as DB

User -> Web : Submit credentials
Web -> Auth : POST /login
Auth -> DB : Find user
DB --> Auth : Record
alt valid
  Auth --> Web : 200 + token
else invalid
  Auth --> Web : 401
end
Web --> User : Result
@enduml
```

### Component

```plantuml
@startuml
package "Online store" {
  [Web app] as web
  [API] as api
  database "Orders DB" as db
}
cloud "Payment provider" as pay

web --> api : HTTPS
api --> db : SQL
api --> pay : REST
@enduml
```

### Activity with swimlanes

```plantuml
@startuml
|Author|
start
:Write draft;
|Reviewer|
:Review;
if (Approved?) then (yes)
  |Author|
  :Publish;
else (no)
  |Author|
  :Revise;
endif
stop
@enduml
```

### C4 with the standard library

```plantuml
@startuml
!include <C4/C4_Container>
Person(customer, "Customer")
System_Boundary(store, "Online store") {
  Container(api, "API", "Node.js")
  ContainerDb(db, "Database", "PostgreSQL")
}
Rel(customer, api, "Uses", "HTTPS")
Rel(api, db, "Reads and writes", "SQL")
SHOW_LEGEND()
@enduml
```

`!include <C4/...>` uses the copy bundled with PlantUML; it needs no network access. Avoid `!include` of remote URLs.

## Rendering locally

- Installed tool: `plantuml -tsvg docs/diagrams/login.puml` (needs Java; Graphviz for some diagram types). `plantuml -checkonly <files>` validates syntax without writing images.
- Container: `docker run --rm -v "$PWD":/data plantuml/plantuml -tsvg /data/docs/diagrams/login.puml`.
- Do not paste private diagrams into public online renderers or PlantUML servers you do not control; the diagram text is encoded into the request.

## Rules

- Quote any name with spaces and give it an alias (`participant "Auth API" as Auth`).
- Same names as the code, same as any Mermaid diagrams elsewhere in the docs.
- Keep generated images out of review diffs where possible; reviewers read the source.
