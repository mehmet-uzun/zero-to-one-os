# Diagrams in documentation

Default to Mermaid inside Markdown for structural and relational diagrams. It is text: it diffs cleanly, needs no build step, renders on the common code hosts and editors, and an agent can read it without vision. Use ASCII only where the project already does, or where Mermaid cannot render (code comments, terminal output). Use an image only for things Mermaid cannot express (real data plots, screenshots).

For syntax details, parse errors and per-type templates, use the `docs-text-diagrams` method.

## Pick the type that matches the relationship

| Relationship | Mermaid type |
|---|---|
| Decision logic, workflow | `flowchart` |
| Service interactions, API calls, messaging | `sequenceDiagram` |
| Data model, schema | `erDiagram` |
| Lifecycle, state machine | `stateDiagram-v2` |
| Type hierarchy | `classDiagram` |
| System context and containers | C4 (`C4Context`, `C4Container`) |
| Chronology | `timeline` |
| Schedule | `gantt` |
| Branching strategy | `gitGraph` |

Do not default to a flowchart for everything: a sequence diagram beats a flowchart for service calls, a timeline beats it for history.

## Rules for every diagram

- Add `accTitle:` (3-8 words) and `accDescr:` (1-2 sentences on one line) for screen readers and agent readers. Types without support (mindmap, timeline, quadrant, sankey, xychart, block, kanban, packet, architecture, radar, treemap) get a descriptive italic sentence directly above the fence instead.
- No `%%{init: ...}%%` directives: they break light and dark theme switching.
- No inline `style` statements: define `classDef` once and apply it with `class`.
- `snake_case` node IDs that match the label.
- Place each diagram next to the text it explains, not in a separate figures section.
- A diagram that repeats the adjacent numbered steps adds nothing; keep the more useful one.
- Break a large diagram into several small ones; use a separate file only when it cannot be broken down.
- Diagram entity names must match the code. `doc-sync` flags diagrams whose entities were renamed, split or removed.

```mermaid
flowchart LR
    accTitle: Request path through the API
    accDescr: A client request passes the gateway, is authenticated, then reaches the orders service, which reads the database.

    client[Client] --> gateway[Gateway]
    gateway --> auth[Auth check]
    auth --> orders[Orders service]
    orders --> db[(Orders DB)]

    classDef store fill:#eef,stroke:#447
    class db store
```

## Keeping a separate `.mmd` file

When a project keeps diagram sources as files (for example `docs/diagrams/<slug>.mmd`) and also embeds them:

- The inline block must be byte-identical to the file.
- Put a marker on the line above the fence so the check can pair them:
  ```markdown
  <!-- mermaid-source: diagrams/request-path.mmd -->
  ```
- `python3 "$SKILL_DIR/scripts/doccheck.py" mermaid docs/` reports any pair that differs (`M005`) or a missing source file (`M004`).

## Images

Alt text describes what a reader who cannot see the image needs: the labeled parts, the relationships between them, and any values the image carries. The topic name alone is not alt text; the nearby heading already says that. Open the image before writing or checking its alt text.
