# Modes and output

## create

Build a new diagram for the question in the handoff. Freeze identity, map the slice, extract with the recipe for the diagram type, compose, return. Every node and edge has evidence or is listed as an unknown.

## sync (keep existing diagrams true to the code)

A wrong diagram is a stale claim, not structure to preserve. A correct diagram must not be rewritten: regenerating an accurate diagram creates diff noise.

1. **Find diagrams** when the handoff does not list them: Mermaid fences in Markdown (`grep -rn '^```mermaid' --include='*.md'`), `.mmd`, `.mermaid`, `.puml`, `.excalidraw`, `.drawio` files.
2. **Read the sources marker** placed under each diagram by an earlier run:
   ```
   <!-- diagram-sources: src/api/routes.ts, src/services/order.ts, db/schema.prisma @ 3f2c1ab -->
   ```
3. **Narrow by change.** With a marker, `git diff --name-only <marker-rev>..HEAD` intersected with the listed paths tells which diagrams can have gone stale; diagrams whose sources did not change are reported as "unchanged, not rechecked". Without a marker, check every claim in the diagram.
4. **Check claims.** For each node, edge, participant, state or entity, find its current evidence. Classify the diagram: `accurate`, `stale` (list each wrong or missing claim with evidence), or `unverifiable` (sources gone; say what is missing).
5. **Return replacement blocks** for stale diagrams only: the file, the exact old fence, the new fence with an updated sources marker at HEAD, the reason per changed claim, and any sentence of surrounding prose that the change makes wrong. The main session applies the diagram and the prose in the same edit.
6. A documentation workflow can call sync on every merge: diagrams then stay current without hand maintenance.

## pr (visualize a change)

1. **Read the diff** against the merge base, not the tip of the base branch: `git diff --find-renames <base>...<head>` and `git diff --name-status <base>...<head>`.
2. **Delta per element:** every node and edge is `added`, `modified`, `removed` or `unchanged`. Include unchanged direct neighbours the change touches: they are the blast radius. A diagram whose every element is `added` describes a change nobody can place.
3. **One hero edge**, two at most: the connection the change is really about.
4. **Lanes** are the reader's mental model (a runtime, a tier, a trust boundary), not the folder tree.
5. **Views:** context, container and component levels only where each is materially narrower than its parent; a flow (sequence) only when the change has an ordered sequence worth following. One good flow beats three thin ones; two diagrams usually beat four.
6. **Walkthrough** for anything non-trivial: 2-12 steps (aim for 3-7). Each step is one change, headline change first, overview last. Heading at most 48 characters built from change words (added, removed, replaced, now, moved, split); body at most 140 characters on what it means for behavior, with numbers when they matter. Plain words, active voice.
7. **Evidence** for removed elements cites the base revision (`path:line @ base`); everything else cites head.
8. Attaching the diagram to a pull request or posting anywhere is the main session's decision after user approval.

## Overrides file (user corrections)

When the user corrects a generated map, the correction goes into a persistent overrides file, never into the generated diagram, so it survives every regeneration. Default location `docs/diagrams/overrides.yml` unless the project already has one.

```yaml
rename:
  - match: src/broadcast/sendBulk.ts        # path glob preferred
    to: Broadcast sender
exclude:
  - "**/*.test.ts"
  - scripts/**
lane:
  - match: infra/**
    lane: infrastructure                    # creates the lane if missing
group:
  - match: packages/shared/**
    group: shared-lib
```

- `match` is a repository-relative path glob; `id:<node-id>` addresses one node only when no path distinguishes it (an external service, a queue). Prefer globs: ids change when code changes.
- `exclude` drops matching nodes and the edges hanging from them.
- Corrections express intent; they cannot add nodes or draw edges. If the map is wrong in a way they cannot express, fix the extraction.
- Report every override that matched nothing: that is drift (the file moved or was deleted), not an error.

## Output formats

### Default: Mermaid text (docs-text-diagrams format)

- One fenced block per diagram, a one-line caption directly below stating what it shows, and the sources marker:
  ````
  ```mermaid
  graph LR
    api["API"] -->|"SQL"| db[("orders DB")]
  ```
  Orders API writes orders to the orders database.
  <!-- diagram-sources: src/api/orders.ts, src/db/client.ts @ 3f2c1ab -->
  ````
- PR deltas as classes:
  ```
  classDef added stroke-width:2px,stroke-dasharray:0
  classDef modified stroke-width:2px,stroke-dasharray:6 3
  classDef removed stroke-dasharray:2 2,opacity:0.6
  class n3,n4 added
  class n2 modified
  ```
  and the hero edge drawn thick: `n1 ==>|"POST /orders"| n2`. Do not rely on color alone; the dash pattern carries the delta.

### Mermaid syntax safety

- No semicolons or pipes inside node, message or edge labels.
- No unescaped angle brackets in labels: write "returns list of User", not `List<User>`.
- In `flowchart`/`graph`, wrap any label with parentheses, brackets or punctuation in double quotes: `A["calls foo(bar)"]`.
- Never use `end` as a node id, and never start a node id with `o` or `x` followed by a dash.
- In `sequenceDiagram`, alias participants with spaces or punctuation: `participant AS as Auth Service`.
- Never use a reserved word as an id or participant: `note`, `end`, `loop`, `alt`, `opt`, `par`, `and`, `else`, `activate`, `deactivate`, `class`, `state`, `click`, `link`.
- In `erDiagram`, entity and attribute names are single identifier-like tokens; put human phrasing in the relationship label.
- Keep labels short; explanation goes in the caption.

### Hand-off model (for editorial-diagrams or editable-canvas-diagrams)

When the handoff asks for a polished HTML/SVG figure or an editable whiteboard file, return a plain model the rendering skill can consume:

```
Diagram: <title>        Type: architecture | sequence | ERD | class | state | dependency
Lanes or groups: <id: label>
Nodes: <id> | <label> | <kind: service, store, external, module, actor, queue> | <lane> | <delta> | <evidence>
Edges: <from> -> <to> | <label: protocol or action> | <sync | async | return> | <delta> | <hero?> | <evidence>
Unknowns: <claim, what is uncertain, which file would resolve it>
```

### Evidence table

Every report carries one row per node and per edge:

| Element | Claim | Evidence | Confidence |
|---|---|---|---|
| `api -> db` | API writes orders with an INSERT | `src/api/orders.ts:42-58` | observed |
| `worker -> mail` | Worker sends receipt mail | `src/jobs/receipt.ts:12` | observed; delivery provider configured by env, not verified |

Confidence is `observed` (read at the cited lines), `inferred` (derived from structure; say from what) or `unknown` (listed under unknowns, not drawn as a fact).
