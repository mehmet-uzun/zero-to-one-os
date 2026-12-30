---
name: docs-text-diagrams
description: "Write or fix diagram-as-code embedded in Markdown, README, wiki, ADR or code comments: mermaid, PlantUML, ASCII; sequence, class, ERD, C4, state, gantt; mermaid parse errors. TR: README'ye diyagram ekle, mermaid ile çiz, metin diyagramı düzelt."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Docs text diagrams

Write version-controlled text diagrams that live inside documentation and code — Mermaid fences, PlantUML files, ASCII sketches — grounded in the real system, safe to parse, and kept accurate as the code changes.

## When to use

- A README, wiki page, ADR, design doc or PR description needs a diagram that renders from text (GitHub, GitLab and most doc sites render Mermaid fences).
- A runtime or request flow, call sequence, lifecycle, data model or non-trivial control flow is easier to grasp as a diagram than as prose.
- A Mermaid fence fails to render ("Parse error on line …"), or a docs build degraded a diagram to a plain code block.
- A code comment, docstring, commit message or terminal output needs a small ASCII sketch.
- Docs are being updated and an existing diagram may have gone stale.

## When not to use

- A polished standalone figure for a post, slide or social card → `editorial-diagrams`.
- A file the user will keep editing in a whiteboard tool (`.excalidraw`, `.drawio`, `.canvas`) → `editable-canvas-diagrams`.
- Converting an existing `.mmd` into a polished figure, or exporting to PNG → `diagram-convert`.
- Mapping a whole codebase or a PR into diagrams with file:line evidence → `codebase-diagrammer`, which hands its output back in this format.
- Pages that are navigation, reference tables or pure configuration: a diagram adds nothing there.

## Requirements

- Nothing for writing diagrams.
- `python3` (3.10+, standard library) for `scripts/mermaid_lint.py`.
- Optional, for a real parse/render check: Mermaid CLI through Node (`npx -y @mermaid-js/mermaid-cli@11`, which downloads a headless browser on first use) or its container image (`minlag/mermaid-cli`); PlantUML through Java or the `plantuml/plantuml` image. Ask before installing either; neither is needed for the lint.
- Never paste private diagrams into public online editors or renderers: the diagram text leaves the machine.

## Choosing the format

| Where it lives / who reads it | Format | Reference |
|---|---|---|
| Markdown rendered by GitHub, GitLab, a wiki or a docs site | Mermaid fence | type references below |
| Code comment, docstring, commit message, terminal, plain-text email | ASCII / box-drawing | [ascii.md](references/ascii.md) |
| Project already uses PlantUML, or needs UML detail Mermaid lacks (deployment with ports, timing, swimlane activity, C4 with legend) | PlantUML | [plantuml.md](references/plantuml.md) |
| Someone will move boxes around by hand afterwards | editable file → `editable-canvas-diagrams` | — |
| Hero figure for a post or slide | `editorial-diagrams` | — |

## Choosing the diagram type

| The page explains… | Mermaid type | Reference |
|---|---|---|
| A request or runtime flow across components, an auth handshake, an agent/tool loop | `sequenceDiagram` | [sequence-diagrams.md](references/sequence-diagrams.md) |
| A lifecycle or state machine (job, order, connection, run phases) | `stateDiagram-v2` | [state-diagrams.md](references/state-diagrams.md) |
| The data model: tables, keys, cardinality | `erDiagram` | [erd-diagrams.md](references/erd-diagrams.md) |
| Branching control flow, decision logic, a pipeline, module dependencies | `flowchart` | [flowcharts.md](references/flowcharts.md) |
| Domain classes, interfaces, inheritance | `classDiagram` | [class-diagrams.md](references/class-diagrams.md) |
| System context, containers or components of an architecture | `C4Context` / `C4Container` / `C4Component` | [c4-diagrams.md](references/c4-diagrams.md) |
| A schedule with phases and milestones; a branching strategy | `gantt`, `gitGraph` | [gantt-and-git-graph.md](references/gantt-and-git-graph.md) |

Load only the reference for the chosen type. Theming and the styled presentation copy: [styling.md](references/styling.md).

## Steps

1. **Decide whether the page needs a diagram.** Add one where the page documents a flow, a sequence, a lifecycle or a data model; skip navigation and configuration pages. A repository usually needs several focused diagrams on the pages that need them, not one big diagram and not one on every page.
2. **Ground it in the source.** Read the routes, handlers, schema, migrations or state enums the diagram describes. Use the codebase's names for participants, states, entities and groups. Do not invent participants, states, entities or edges the code does not support; if something is unknown, leave it out and say so in the caption or your reply.
3. **Pick the format and type** from the tables above and load that one reference.
4. **If a diagram already exists, decide before writing.** Still accurate → leave it untouched (rewriting a correct diagram is diff noise). Made inaccurate by a code change → update it in the same edit as the surrounding prose. Broken (renders as a parse error or was degraded to a plain code fence) → read the parser error, fix the syntax, restore the ` ```mermaid ` fence and remove any leftover failure comment.
5. **Write the diagram.**
   - One sentence above it saying what it shows ("How a checkout request reaches the payment provider").
   - The diagram, using subgraphs / boundaries / boxes to group related parts.
   - One short caption line directly below it.
   - At most about 20 nodes (fewer for sequence and ER: ~12 messages, ~8 entities). Above that, split into an overview plus detail diagrams.
   - A legend only when more than five node kinds are in play.
   - Keep labels short; explanations go into the prose or the caption.
6. **Apply the syntax safety rules** below while writing, not after.
7. **Validate** (see *Verification*), fix every error, and re-run.
8. **For presentation use only**, add a second, styled copy next to the plain one (see [styling.md](references/styling.md)); keep the plain one in the docs.

## Syntax safety

These rules prevent the most common render failures. When in doubt, rephrase the label.

- No semicolons or pipes inside node, message or edge labels.
- No raw `<` or `>` in labels: write "returns Promise of User", not "returns Promise<User>"; use `≤`, `≥` or words for comparisons. `<br>` is the only HTML to rely on, and only where needed.
- Flowchart: wrap any label containing parentheses, brackets, braces or other punctuation in double quotes: `A["calls foo(bar)"]`, `B{"a[i] equals x?"}`.
- Flowchart: never use lowercase `end` as a node id (use `End` or another id); never let a node id that starts with `o` or `x` follow a link directly (`dev---ops` parses as a circle edge) — add a space or capitalize.
- Sequence: participant names with spaces or punctuation need an alias (`participant AS as Auth Service`); never use a keyword as a participant id or alias (`note`, `end`, `loop`, `alt`, `opt`, `par`, `and`, `else`, `rect`, `critical`, `break`, `activate`, `deactivate`, `box`, `class`, `state`, `click`, `link`). A notification participant is `Notifier`, not `Note`.
- ER: entity and attribute names are single identifier-like tokens; keys are only `PK`, `FK`, `UK` (comma-separated); multi-word relationship labels are quoted.
- Class: generics with tildes (`List~Order~`), never angle brackets.
- Every `alt`/`opt`/`loop`/`par`/`subgraph`/composite state is closed; every `+` activation has its `-`.
- `%%{init: …}%%` directives and `---` frontmatter go on the very first line of the fence, never at the end.
- No emoji in labels (several renderers and converters drop or reject them).

## Verification

```bash
python3 scripts/mermaid_lint.py README.md docs/          # from this skill's directory; add --strict to fail on warnings
```

The lint must report `0 error(s)`. It catches the traps above (reserved ids, unquoted punctuation, unbalanced blocks, invalid ER cardinality and keys, angle-bracket generics, undeclared C4 aliases, unknown git branches); it is not a full parser.

Then parse for real when a renderer is available (ask before the first download):

```bash
npx -y @mermaid-js/mermaid-cli@11 -i docs/diagram.mmd -o "$TMPDIR/diagram.svg"
npx -y @mermaid-js/mermaid-cli@11 -i README.md -o "$TMPDIR/README.rendered.md"   # renders every fence; fails on the first parse error
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/data:ro -v "$TMPDIR":/out minlag/mermaid-cli -i /data/docs/diagram.mmd -o /out/diagram.svg
plantuml -checkonly docs/diagrams/*.puml
```

A zero exit code plus a non-empty output file is the pass condition; on failure, show the parser message, fix, and re-run. Finally, check the target platform: hosted renderers can lag behind the CLI, so experimental types (C4, `layout: elk`, newer `*-beta` types) may not render there. Report which checks ran; if no real parser was available, say the diagram was linted but not parsed.

To confirm the lint itself works: `python3 tests/test_mermaid_lint.py`.

## Pitfalls

- Inventing structure to make a diagram look complete. A missing edge is better than a false one.
- Regenerating every diagram on each docs update: unchanged, accurate diagrams stay byte-for-byte the same.
- Updating code without the diagram that describes it, or updating the diagram in a separate change from the prose around it.
- One giant diagram for the whole system. Split by question: one flow, one lifecycle, one data model per diagram.
- Color as the only carrier of meaning; host themes (including dark mode) change colors.
- Renaming things in the diagram ("Message bus" for a specific product) so the diagram and the code no longer match. Use the code's names; generalize only for an executive audience and only in that copy.
- Using an online live editor for convenience with private architecture or schema details.
- ASCII diagrams wider than the comment column, or mixed tabs and spaces that break alignment.

## References

- Types: [flowcharts.md](references/flowcharts.md), [sequence-diagrams.md](references/sequence-diagrams.md), [class-diagrams.md](references/class-diagrams.md), [erd-diagrams.md](references/erd-diagrams.md), [state-diagrams.md](references/state-diagrams.md), [c4-diagrams.md](references/c4-diagrams.md), [gantt-and-git-graph.md](references/gantt-and-git-graph.md)
- Other formats: [ascii.md](references/ascii.md), [plantuml.md](references/plantuml.md)
- Theming and presentation copies: [styling.md](references/styling.md)
- Lint: `scripts/mermaid_lint.py` (tests in `tests/test_mermaid_lint.py`)
