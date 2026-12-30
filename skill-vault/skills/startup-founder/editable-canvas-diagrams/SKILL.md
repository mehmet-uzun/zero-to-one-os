---
name: editable-canvas-diagrams
description: "Create, read, diff or update whiteboard files meant for further editing in another tool: .excalidraw, .drawio, .canvas (JSON Canvas); sketch, mind map, research board. TR: excalidraw dosyası, drawio diyagramı, düzenlenebilir beyaz tahta, zihin haritası."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Editable canvas diagrams

Write, read, compare and update whiteboard files that people keep editing in their own tool — Excalidraw scenes, draw.io diagrams and JSON Canvas boards — with the exact schema each tool expects, so the file opens cleanly and stays editable.

## When to use

- The user wants a `.excalidraw`, `.drawio` or `.canvas` file, or says "something I can edit", "a whiteboard", "a board", "a mind map", "a sketch I can move boxes in".
- An existing whiteboard file must be explained, compared with another, or updated after a change.
- A note app's canvas view needs a mind map, kanban board or research board as a `.canvas` file.

## When not to use

- A finished, polished figure for a post, slide or social card → `editorial-diagrams`.
- A diagram embedded as text in Markdown, a README or a code comment → `docs-text-diagrams`.
- Redrawing an existing `.drawio` or `.excalidraw` as a polished figure, or exporting a figure to PNG → `diagram-convert`.
- Deriving the architecture from source code with file:line evidence → `codebase-diagrammer` first; it can hand the model to this skill.

If it is unclear whether the user wants an editable file or a finished figure, ask one short question.

## Requirements

- Nothing to write the files (plain JSON and XML).
- `python3` (3.10+, standard library) for `scripts/canvas_check.py`.
- Optional: the draw.io desktop app for PNG/SVG/PDF export through `scripts/drawio_export.sh`.
- Optional and off by default: `scripts/excalidraw_upload.py` creates a public share link on the Excalidraw service. It needs the `cryptography` package and runs only when the user explicitly asks for a share link and approves sending the diagram to that third-party service.

## Choosing the format

| Signal | Format | Reference |
|---|---|---|
| Hand-drawn look, architecture sketch, quick whiteboard, the user mentions Excalidraw | `.excalidraw` | [excalidraw.md](references/excalidraw.md) |
| Precise layout, several pages, containers and swimlanes, the user mentions draw.io or diagrams.net, docs that embed `.drawio` exports | `.drawio` | [drawio.md](references/drawio.md) |
| Notes, files and links on a board; mind map, kanban, research board; a note app with a canvas view | `.canvas` (JSON Canvas 1.0) | [json-canvas.md](references/json-canvas.md) |

If the user's tool is known, use its native format. Otherwise: architecture and flow sketches → Excalidraw; formal multi-page diagrams → draw.io; note-centric boards → JSON Canvas.

## Steps

1. **Pick the format** from the table and load only its reference.
2. **Existing file? Do not read it raw in the main conversation.** These files are mostly coordinates and styling (4k–22k tokens for one scene). Run `python3 scripts/canvas_check.py --summary <file>` from this skill's directory, or delegate with a task template from [references/delegation.md](references/delegation.md). Then decide: if the layout still fits, add or move only what changed and keep every existing id; if the system's shape changed, say so and regenerate.
3. **Plan the content.** Nodes, groups and labelled connections from the user's material or the code; about 15 nodes per file (split into an overview plus per-area files or pages beyond that). Label connections with the protocol or verb (`HTTP`, `SQL`, `publishes`). Do not invent components, and do not invent optional schema fields you are unsure about; omit them, the tools fill defaults on load.
4. **Write the file** following the format reference: z-order (background zones, then each node with its label and its connectors, then titles and annotations; draw.io edges right after the title), two-way bindings (Excalidraw labels and arrows), integer coordinates (JSON Canvas), minimum sizes (labelled shape 120 × 60, text 16px or more), one meaning per color.
5. **Validate.** `python3 scripts/canvas_check.py <file>` must report 0 errors. Fix warnings too unless there is a stated reason (for example an existing file whose layout the user wants kept).
6. **Preview when a renderer exists.** For draw.io: `bash scripts/drawio_export.sh -f png <file>` (checks the exit code, stderr and the output file). For Excalidraw and JSON Canvas, open the file in the user's app or export from it. Deliver the editable file together with its preview where possible; if the user later edits the file, re-render from their edited version rather than from your earlier source.
7. **Deliver.** File path, the `--summary` digest (what is on the board), the check result, preview path or "no preview available", and how to open it (drag into the Excalidraw app, open in draw.io, place in the notes vault).

## Sharing (opt-in only)

When the user explicitly asks for a shareable Excalidraw link: state that the scene will be encrypted locally and uploaded to the public Excalidraw share service, and that anyone with the link can open it; wait for approval; then run `python3 scripts/excalidraw_upload.py --confirm-public-upload <file>`. Never upload on your own initiative, never for files containing credentials or customer data the user has not cleared, and never as a step in the normal flow.

## Verification

```bash
python3 scripts/canvas_check.py path/to/file.excalidraw          # 0 error(s)
python3 scripts/canvas_check.py --summary path/to/file.drawio    # check + text digest
bash scripts/drawio_export.sh -f png path/to/file.drawio         # optional preview; exit 0 and "OK ... bytes"
```

What the check enforces:

- **Excalidraw:** envelope fields; unique ids; no `label` property; text ↔ container binding on both sides and text right after its container; arrows bound to existing shapes (not to text) and listed in their `boundElements`; at least two points; font size ≥ 14; text contrast ≥ 4.5:1 against the background; labelled shapes ≥ 120 × 60.
- **draw.io:** XML parses; compressed pages decode; unique ids; root cells `0` and `1`; parents exist; vertices have geometry; edges reference existing cells or carry explicit points; edges placed before boxes; 30px margin inside containers; no background color.
- **JSON Canvas:** the eight validity rules of the spec plus integer coordinates, `#`-prefixed subpaths and "group before its children".

The script tests: `python3 tests/test_canvas_check.py`, `python3 tests/test_excalidraw_upload.py` (offline). Report which checks ran; without a renderer, say the file was validated but not visually previewed.

## Pitfalls

- A `label` property on an Excalidraw shape: silently ignored, the boxes come out blank.
- Binding only one side (shape lists the text but the text has no `containerId`, or the reverse).
- Emitting all shapes, then all texts, then all arrows: wrong stacking and detached labels.
- Reading a 20k-token scene into the main conversation "just to check the names".
- Regenerating a user's carefully arranged file when only one node changed, or changing ids of untouched elements.
- Floats in JSON Canvas coordinates, sides like `east`, or colors outside `"1"`–`"6"` and `#RRGGBB`.
- draw.io edges declared after boxes (they draw on top), labels sitting on lines, children hugging the frame border.
- Light gray text on white, or default dark text on a dark scene.
- Uploading a diagram to a public service because it is convenient.
- Claiming the diagram "looks right" without having rendered it.

## References

- Formats: [excalidraw.md](references/excalidraw.md), [drawio.md](references/drawio.md), [json-canvas.md](references/json-canvas.md)
- Large files and subagent task templates: [delegation.md](references/delegation.md)
- Examples (all pass the check): `examples/order-service.excalidraw`, `examples/service-map.drawio`, `examples/mind-map.canvas`, `examples/project-board.canvas`, `examples/research-board.canvas`
- Scripts: `scripts/canvas_check.py`, `scripts/drawio_export.sh`, `scripts/excalidraw_upload.py` (opt-in)
