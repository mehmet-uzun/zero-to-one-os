# Excalidraw (`.excalidraw`)

A hand-drawn-looking whiteboard scene stored as JSON. It opens in the Excalidraw web app or desktop app (File → Open, or drag and drop), in editor plugins that embed Excalidraw, and in note apps with an Excalidraw extension.

## File envelope

```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "editable-canvas-diagrams",
  "elements": [],
  "appState": { "viewBackgroundColor": "#ffffff", "gridSize": 20 },
  "files": {}
}
```

`files` holds embedded images; leave it empty unless you embed one.

## Elements

Required on every element: `type`, `id` (unique string), `x`, `y`, `width`, `height`. Defaults you can omit: `strokeColor` `#1e1e1e`, `backgroundColor` `transparent`, `fillStyle` `solid`, `strokeWidth` 2, `roughness` 1 (hand-drawn), `opacity` 100, `angle` 0. Excalidraw fills in `seed`, `version`, `versionNonce` and similar bookkeeping on load; do not invent values for fields you are unsure about.

| Type | Notes |
|---|---|
| `rectangle` | `"roundness": {"type": 3}` for rounded corners |
| `ellipse`, `diamond` | Same fields as rectangle |
| `text` | `text`, `originalText` (same string), `fontSize`, `fontFamily` (1 = hand-drawn, 2 = normal, 3 = code), `textAlign`, `verticalAlign` |
| `arrow`, `line` | `points`: list of `[dx, dy]` offsets from the element's `x`, `y`, first point `[0, 0]`; `endArrowhead`: `null` · `"arrow"` · `"bar"` · `"dot"` · `"triangle"`; `strokeStyle`: `solid` · `dashed` · `dotted` |
| `frame` | Named frame grouping other elements (`name`); children carry `frameId` |

### Labelled shape: container binding

There is no `label` property. A label is a separate `text` element bound both ways:

```json
{ "type": "rectangle", "id": "api", "x": 100, "y": 100, "width": 200, "height": 80,
  "roundness": { "type": 3 }, "backgroundColor": "#d0bfff", "fillStyle": "solid",
  "boundElements": [{ "id": "api_label", "type": "text" }] },
{ "type": "text", "id": "api_label", "x": 110, "y": 128, "width": 180, "height": 25,
  "text": "API service", "originalText": "API service", "fontSize": 20, "fontFamily": 1,
  "textAlign": "center", "verticalAlign": "middle", "containerId": "api", "autoResize": true }
```

- The shape lists the text in `boundElements`; the text points back with `containerId`. Both sides, always.
- Place the bound text immediately after its container in `elements`.
- The text's own `x`, `y`, `width`, `height` are approximate; Excalidraw re-centres it on load.
- Works on rectangle, ellipse and diamond.

### Labelled arrow

Same binding: the arrow lists the text in `boundElements`, the text has `containerId` set to the arrow id.

### Arrow bound to shapes

```json
{ "type": "arrow", "id": "a1", "x": 300, "y": 140, "width": 150, "height": 0,
  "points": [[0, 0], [150, 0]], "endArrowhead": "arrow",
  "startBinding": { "elementId": "api", "fixedPoint": [1, 0.5] },
  "endBinding":   { "elementId": "db",  "fixedPoint": [0, 0.5] } }
```

- `fixedPoint` is a relative position on the target: top `[0.5, 0]`, bottom `[0.5, 1]`, left `[0, 0.5]`, right `[1, 0.5]`.
- Also add `{ "id": "a1", "type": "arrow" }` to the `boundElements` of both shapes, so the arrow follows them when they move.
- Bind arrows to shapes, not to their text labels.

### Standalone text

Titles and annotations have no container. `x` is the left edge: to centre at `cx`, set `x ≈ cx − (len(text) × fontSize × 0.5) / 2`. Do not rely on `textAlign` or `width` for placement.

## Drawing order (z-order)

Array order is z-order: first is at the back.

1. Background zones (large, low-opacity rectangles).
2. For each node: the shape, then its bound text, then its outgoing arrows and their labels.
3. Standalone titles, annotations and decorations last, so they sit on top.

Bad: all rectangles, then all texts, then all arrows. Labels detach visually and editing becomes painful.

## Sizing

- Body text `fontSize` 16 or more; titles 20 or more; secondary annotations 14 at the very least, sparingly. Never below 14.
- Smallest labelled shape 120 × 60. Leave 20–30px between elements; prefer fewer, larger elements.
- About 15 nodes per scene. Bigger systems get a top-level scene plus one scene per subsystem.

## Color

Pastel fills for shapes, saturated colors for strokes and arrows. Use one meaning per color across the scene.

| Use | Fill | Stroke / arrow |
|---|---|---|
| Primary, input | `#a5d8ff` | `#4a9eed` |
| Success, output | `#b2f2bb` | `#22c55e` |
| Warning, external | `#ffd8a8` | `#f59e0b` |
| Processing, special | `#d0bfff` | `#8b5cf6` |
| Error, critical | `#ffc9c9` | `#ef4444` |
| Notes, decisions | `#fff3bf` | `#f59e0b` |
| Storage, data | `#c3fae8` | `#06b6d4` |
| Analytics, metrics | `#eebefa` | `#ec4899` |

Background zones (opacity 30–35): `#dbe4ff` UI layer, `#e5dbff` logic layer, `#d3f9d8` data layer.

Text contrast: the default `#1e1e1e` on white is best; nothing lighter than `#757575` on white; for colored text on light fills use dark variants (`#15803d`, `#2563eb`). No emoji in text; the hand-drawn font does not render them.

## Dark scenes

Put one very large dark rectangle first (it becomes the background) and set text colors explicitly:

```json
{ "type": "rectangle", "id": "darkbg", "x": -4000, "y": -3000, "width": 10000, "height": 7500,
  "backgroundColor": "#1e1e2e", "fillStyle": "solid", "strokeColor": "transparent", "strokeWidth": 0 }
```

| Role | Color |
|---|---|
| Primary text | `#e5e5e5` (set on every text, including bound labels) |
| Secondary text | `#a0a0a0` |
| Fills | `#1e3a5f` primary, `#1a4d2e` success, `#2d1b69` processing, `#5c3d1a` warning, `#5c1a1a` error, `#1a4d4d` storage |
| Strokes | The saturated strokes above; `#555555` for subtle borders |

Never use `#555` or darker for text on a dark scene.

## Updating an existing scene

- Read it first (through a subagent or `scripts/canvas_check.py --summary`, see [delegation.md](delegation.md)).
- If the layout still fits, add or move only the elements that changed and keep every existing id.
- If the shape of the system changed, say so and regenerate the scene instead of patching it into a tangle.
- Arrows labelled with the protocol or verb (`HTTP`, `gRPC`, `SQL`, `publishes`) carry more than unlabelled lines.

## Common mistakes

| Mistake | Effect | Fix |
|---|---|---|
| `"label": {"text": …}` on a shape | Silently ignored; blank boxes | Bound text element |
| Binding on one side only | Label floats free or never attaches | `boundElements` on the shape and `containerId` on the text |
| Text not right after its container | Wrong stacking, confusing edits | Reorder |
| Arrow bound to a text element | Arrow attaches to the label, not the box | Bind to the shape |
| Arrow missing from the shape's `boundElements` | Arrow stays behind when the shape moves | Add it |
| Long labels on short arrows | Label overflows the line | Shorten or lengthen the arrow |
| Missing `originalText` / `autoResize` | Text reflows badly | Set both |
| Light gray text on white | Unreadable | `#1e1e1e` or at least `#757575` |
