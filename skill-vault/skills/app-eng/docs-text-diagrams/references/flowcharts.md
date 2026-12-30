# Flowcharts

Processes, algorithms, decision trees, pipelines and dependency graphs. Use `flowchart` (the newer keyword); `graph` is an older alias with the same syntax.

## Direction

```mermaid
flowchart TD
    A --> B
```

`TD` / `TB` top to bottom (default), `BT` bottom to top, `LR` left to right, `RL` right to left. Prefer `LR` for pipelines and `TD` for hierarchies and decision trees.

## Node shapes

| Syntax | Shape | Typical meaning |
|---|---|---|
| `A[Text]` | Rectangle | Step, action, component |
| `A(Text)` | Rounded rectangle | Soft step, service |
| `A([Text])` | Stadium / pill | Start or end |
| `A[[Text]]` | Subroutine | Call into another process |
| `A[(Text)]` | Cylinder | Database, data store |
| `A((Text))` | Circle | Connector, event |
| `A>Text]` | Flag | Signal, note-like marker |
| `A{Text}` | Rhombus | Decision |
| `A{{Text}}` | Hexagon | Preparation, condition setup |
| `A[/Text/]` | Parallelogram | Input / output |
| `A[\Text\]` | Alternate parallelogram | Input / output (alternate) |
| `A[/Text\]` | Trapezoid | Manual operation |
| `A[\Text/]` | Alternate trapezoid | Manual operation (alternate) |

Use one shape per meaning across the diagram. A legend is only needed when more than five node kinds appear.

## Links

```mermaid
flowchart LR
    A --> B
    B --- C
    C -.-> D
    D ==> E
    E -->|label| F
    F -- label --> G
```

| Syntax | Meaning |
|---|---|
| `-->` | Arrow |
| `---` | Open link, no arrow |
| `-.->` / `-.-` | Dotted (optional, async, passive) |
| `==>` / `===` | Thick (the main path) |
| `-->|text|` or `-- text -->` | Labelled link |
| `A --> B & C` / `B & C --> D` | Fan-out / fan-in in one statement |
| `A --> B --> C` | Chaining |

Longer links rank further apart: `--->` spans one extra rank, `---->` two.

## Subgraphs

Group related nodes and keep the codebase's own names for the groups.

```mermaid
flowchart TB
    client([Client]) --> api

    subgraph backend [Backend services]
        direction LR
        api[API gateway] --> orders[Order service]
        orders --> db[(Orders DB)]
    end

    orders -.->|event| bus[[Event bus]]
```

- `subgraph id [Title]` gives the group a stable id plus a readable title; links can target the id.
- `direction` inside a subgraph overrides the outer direction for that group only (ignored when a node inside links to a node outside).
- Nest at most two levels; deeper nesting stops being readable in rendered Markdown.

## Styling (optional)

Keep the documentation version unstyled; add a styled copy only when the diagram goes into a presentation (see [styling.md](styling.md)).

```mermaid
flowchart LR
    A[Normal] --> B[Highlighted]:::focus
    classDef focus fill:#fde8df,stroke:#c2410c,stroke-width:2px
```

## Patterns

### Branching decision

```mermaid
flowchart TD
    input[Input] --> check{Valid?}
    check -->|Yes| process[Process]
    check -->|No| reject[Reject with error]
    process --> done([Done])
    reject --> done
```

### Retry loop

```mermaid
flowchart TD
    attempt[Try operation] --> ok{Success?}
    ok -->|Yes| next[Continue]
    ok -->|No| retry{Retries left?}
    retry -->|Yes| attempt
    retry -->|No| fail([Abort and alert])
```

### Algorithm with code-like labels

Labels containing parentheses, brackets, braces or other punctuation must be quoted. Write comparisons with words or Unicode symbols (`≤`, `≥`, `≠`) instead of `<` and `>`, which renderers may read as HTML.

```mermaid
flowchart TD
    start([Start binary search]) --> init["low = 0, high = n - 1"]
    init --> cond{"low ≤ high?"}
    cond -->|No| missing["Return -1"]
    cond -->|Yes| mid["mid = low + (high - low) / 2"]
    mid --> hit{"a[mid] equals target?"}
    hit -->|Yes| found["Return mid"]
    hit -->|No| less{"a[mid] below target?"}
    less -->|Yes| up["low = mid + 1"]
    less -->|No| down["high = mid - 1"]
    up --> cond
    down --> cond
```

### CI/CD pipeline with stages

```mermaid
flowchart LR
    subgraph ci [CI]
        checkout[Checkout] --> install[Install deps] --> lint[Lint] --> test[Test] --> build[Build]
    end
    subgraph cd [Delivery]
        staging[Deploy to staging] --> e2e[E2E tests] --> approve{Manual approval?}
        approve -->|Approved| prod[Deploy to production]
        approve -->|Rejected| fix[Fix and resubmit]
    end
    commit([Commit pushed]) --> checkout
    build --> staging
    test -->|Failed| notify[Notify author]
    prod --> health{Health check?}
    health -->|Pass| live([Live])
    health -->|Fail| rollback[Roll back]
```

### Dependency graph

```mermaid
flowchart LR
    app[app] --> auth[auth]
    app --> billing[billing]
    billing --> auth
    billing --> db[db-client]
    auth --> db
```

## Pitfalls specific to flowcharts

- A node id written in lowercase `end` breaks the parser; use `End`, `END` or another id.
- A link followed directly by a lowercase `o` or `x` turns into a circle or cross edge: `dev---ops` parses as `dev---o` + `ps`. Add a space (`dev--- ops`) or capitalize (`dev---Ops`).
- Unquoted parentheses, brackets, braces, `;`, `|` or `<`/`>` inside a label break parsing. Quote the label or rephrase.
- One process per diagram. Above roughly 20 nodes, split into an overview and detail diagrams.
- Every outgoing edge of a decision gets a label.
