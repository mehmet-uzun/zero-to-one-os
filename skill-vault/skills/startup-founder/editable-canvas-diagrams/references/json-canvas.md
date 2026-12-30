# JSON Canvas 1.0 (`.canvas`)

An open format for infinite-canvas boards: cards of Markdown text, embedded files, web links and groups, connected by edges. Note apps with a canvas view read and write it; the specification is published at jsoncanvas.org (version 1.0).

## Top level

```json
{ "nodes": [], "edges": [] }
```

Both arrays are optional. Node order is z-order: the first node is drawn at the back, the last on top. Put each group before the nodes it contains so it renders behind them.

## Nodes

All nodes:

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | string | Unique across nodes and edges |
| `type` | yes | string | `text`, `file`, `link` or `group` |
| `x`, `y` | yes | integer | Top-left corner in pixels; may be negative; `y` grows downward |
| `width`, `height` | yes | integer | Pixels |
| `color` | no | canvasColor | See *Colors* |

Per type:

| Type | Field | Required | Notes |
|---|---|---|---|
| `text` | `text` | yes | Markdown |
| `file` | `file` | yes | Path to a file inside the vault or workspace |
| `file` | `subpath` | no | Heading or block reference, starts with `#` |
| `link` | `url` | yes | External URL |
| `group` | `label` | no | Group title |
| `group` | `background` | no | Path to a background image |
| `group` | `backgroundStyle` | no | `cover` (fill), `ratio` (keep aspect), `repeat` (tile) |

## Edges

| Field | Required | Default | Values |
|---|---|---|---|
| `id` | yes | — | Unique string |
| `fromNode` | yes | — | Existing node id |
| `fromSide` | no | — | `top`, `right`, `bottom`, `left` |
| `fromEnd` | no | `none` | `none`, `arrow` |
| `toNode` | yes | — | Existing node id |
| `toSide` | no | — | `top`, `right`, `bottom`, `left` |
| `toEnd` | no | `arrow` | `none`, `arrow` |
| `color` | no | — | canvasColor |
| `label` | no | — | Text on the edge |

## Colors

`canvasColor` is either a hex string (`"#FF0000"`) or a preset `"1"`–`"6"`: red, orange, yellow, green, cyan, purple. Applications choose the exact preset shades, so presets follow the user's theme; hex does not.

## IDs

Any unique string works. Applications commonly use 16-character lowercase hex (`"6f0ad84f44ce9c17"`, a random 64-bit value). Generate fresh ones (`python3 -c "import secrets; print(secrets.token_hex(8))"`) rather than inventing sequences; when editing an existing board, keep every existing id.

## Layout guidance

| Node | Width | Height |
|---|---|---|
| Small text card | 200–300 | 80–150 |
| Medium text card | 300–450 | 150–300 |
| Large text card | 400–600 | 300–500 |
| File preview | 300–500 | 200–400 |
| Link preview | 250–400 | 100–200 |

- 20–50px padding inside groups; 50–100px between nodes.
- Snap coordinates to multiples of 10 or 20.
- Text height grows with content: allow about 24px per line of body text plus padding.

## Validity rules

1. Every `id` is unique across nodes and edges.
2. `fromNode` and `toNode` reference existing node ids.
3. Each node type has its required fields; `x`, `y`, `width`, `height` are integers.
4. `type` is one of `text`, `file`, `link`, `group`.
5. `backgroundStyle` is one of `cover`, `ratio`, `repeat`.
6. `fromSide` and `toSide` are one of `top`, `right`, `bottom`, `left`.
7. `fromEnd` and `toEnd` are one of `none`, `arrow`.
8. Colors are `"1"`–`"6"` or a `#RRGGBB` hex string.

`scripts/canvas_check.py` enforces all eight plus "group before its children".

## Patterns

### Mind map

A central text card, branches to the right and left with `fromSide`/`toSide` set, second-level cards further out. Color one branch per theme with presets.

```json
{
  "nodes": [
    {"id": "c0a1f3b2d4e5f601", "type": "text", "x": 0, "y": 0, "width": 260, "height": 90, "text": "# Launch plan", "color": "6"},
    {"id": "c0a1f3b2d4e5f602", "type": "text", "x": 360, "y": -140, "width": 220, "height": 70, "text": "## Audience", "color": "5"},
    {"id": "c0a1f3b2d4e5f603", "type": "text", "x": 360, "y": 140, "width": 220, "height": 70, "text": "## Channels", "color": "4"},
    {"id": "c0a1f3b2d4e5f604", "type": "text", "x": 660, "y": -180, "width": 220, "height": 60, "text": "Early adopters"},
    {"id": "c0a1f3b2d4e5f605", "type": "text", "x": 660, "y": 120, "width": 220, "height": 60, "text": "Newsletter"}
  ],
  "edges": [
    {"id": "e0a1f3b2d4e5f601", "fromNode": "c0a1f3b2d4e5f601", "fromSide": "right", "toNode": "c0a1f3b2d4e5f602", "toSide": "left"},
    {"id": "e0a1f3b2d4e5f602", "fromNode": "c0a1f3b2d4e5f601", "fromSide": "right", "toNode": "c0a1f3b2d4e5f603", "toSide": "left"},
    {"id": "e0a1f3b2d4e5f603", "fromNode": "c0a1f3b2d4e5f602", "fromSide": "right", "toNode": "c0a1f3b2d4e5f604", "toSide": "left"},
    {"id": "e0a1f3b2d4e5f604", "fromNode": "c0a1f3b2d4e5f603", "fromSide": "right", "toNode": "c0a1f3b2d4e5f605", "toSide": "left"}
  ]
}
```

### Kanban board

Groups as columns (`"label": "To do"`, `"In progress"`, `"Done"`) placed side by side, task cards inside them, no edges. Groups come first in `nodes`. See `examples/project-board.canvas`.

### Research board

The question as a central text card; papers and notes as `file` nodes on the left (with `subpath` to the relevant heading), sources as `link` nodes, figures on the right; edges labelled with the relation (`supports`, `contradicts`, `informs`). See `examples/research-board.canvas`.

### Flowchart

Text cards with `**Start**` / `**End**`, a decision card colored yellow (`"3"`), edges labelled `Yes` / `No` with `fromSide` and `toSide` set so lines do not cross cards.
