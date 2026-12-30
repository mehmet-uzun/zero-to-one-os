# draw.io / diagrams.net (`.drawio`)

An XML document of cells (`mxCell`) that opens in the draw.io desktop app, the web editor, and the editor plugins that embed it. Edit the `.drawio` source; never hand-edit an exported `.drawio.png` or `.drawio.svg`.

## Skeleton

Write uncompressed XML so diffs stay readable:

```xml
<mxfile host="editable-canvas-diagrams">
  <diagram id="page-1" name="Overview">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" page="0" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>

        <!-- Title -->
        <mxCell id="title" value="Order service" style="text;html=1;fontSize=20;fontStyle=1;align=left;" vertex="1" parent="1">
          <mxGeometry x="40" y="20" width="300" height="30" as="geometry"/>
        </mxCell>

        <!-- Edges: right after the title so they render behind the boxes -->
        <mxCell id="e1" value="REST" style="endArrow=classic;html=1;edgeStyle=orthogonalEdgeStyle;rounded=1;" edge="1" parent="1" source="api" target="db">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <!-- Vertices -->
        <mxCell id="api" value="API" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;" vertex="1" parent="1">
          <mxGeometry x="40" y="80" width="160" height="60" as="geometry"/>
        </mxCell>
        <mxCell id="db" value="Orders DB" style="shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;size=12;fillColor=#d5e8d4;strokeColor=#82b366;" vertex="1" parent="1">
          <mxGeometry x="300" y="70" width="120" height="80" as="geometry"/>
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

- Cells `0` and `1` are the root and default layer; every other cell has a `parent`.
- `vertex="1"` for shapes, `edge="1"` for connectors. Edges name `source` and `target` by id.
- Child cells of a container use coordinates relative to that container.
- One `<diagram>` per page; several pages are fine for overview + detail.
- A diagram saved by the app may be compressed (the `<diagram>` text is base64 of raw-deflated, URL-encoded XML). `scripts/canvas_check.py` decodes it; to edit, decode it, edit the XML, and save it uncompressed (the app reads both).

## Styles worth knowing

| Purpose | Style fragment |
|---|---|
| Rounded box | `rounded=1;whiteSpace=wrap;html=1;` |
| Database | `shape=cylinder3;boundedLbl=1;size=12;` |
| Text only | `text;html=1;align=left;verticalAlign=middle;` |
| Container / group frame | `swimlane;startSize=30;` or `rounded=1;container=1;` |
| Orthogonal edge | `edgeStyle=orthogonalEdgeStyle;rounded=1;` |
| Dashed edge | `dashed=1;` |
| No arrowhead | `endArrow=none;` |
| Line breaks in a label | `html=1` and `&lt;br&gt;` in `value` |

## Layout rules

- **Edges behind boxes.** Put edge cells right after the title, before the vertices; later cells draw on top.
- **Frame margin.** Elements inside a background frame keep at least 30px from its border; account for `rounded=1` corners and stroke width. Check: frame `y=20, height=400` spans 20–420, so inner elements live between `y=50` and `y=390`.
- **Edge labels off the line.** Move a label with the label offset inside the edge geometry: `<mxPoint x="0" y="-40" as="offset"/>` places it above, positive `y` below. Keep edge ends at least 20px from neighbouring labels.
- **Edges to text cells.** `exitX` / `exitY` do not work on text cells; give the edge explicit points:

  ```xml
  <mxCell id="e9" style="edgeStyle=orthogonalEdgeStyle;endArrow=classic;html=1;" edge="1" parent="1">
    <mxGeometry relative="1" as="geometry">
      <mxPoint x="640" y="500" as="sourcePoint"/>
      <mxPoint x="120" y="500" as="targetPoint"/>
      <Array as="points">
        <mxPoint x="640" y="560"/>
        <mxPoint x="120" y="560"/>
      </Array>
    </mxGeometry>
  </mxCell>
  ```

- **Alignment.** A cell's centre is `x + width / 2`, `y + height / 2`; align rows and columns on centres.
- **Background.** Leave `background` unset on `mxGraphModel` (transparent adapts to light and dark themes) and set `page="0"`.
- **Label length.** Service name on one line; name plus a short detail on two lines with `&lt;br&gt;`. For CJK labels allow 30–40px per character so text does not wrap unexpectedly.
- **Direction.** Prefer two one-way arrows over one bidirectional arrow when the two directions mean different things. Use line style for flow type (for example dashed for ingestion, solid for queries, dotted for control) and say so in a legend.
- **Progressive disclosure.** Context, system, component, deployment, data flow and sequence views are separate pages, not one crowded page.

## Exporting

The draw.io desktop app has a command-line export mode. `scripts/drawio_export.sh` wraps it and verifies the result:

```bash
bash scripts/drawio_export.sh -f png -s 2 docs/architecture.drawio          # -> docs/architecture.drawio.png
bash scripts/drawio_export.sh -f svg docs/architecture.drawio
```

The underlying call is `drawio -x -f png -s 2 -t -o out.png in.drawio` (`-x` export, `-f` format, `-s` scale, `-t` transparent background for PNG, `-o` output). On macOS the binary lives inside the app bundle (`/Applications/draw.io.app/Contents/MacOS/draw.io`). On a headless Linux machine it may need a virtual display (`xvfb-run`) and, as root, `--no-sandbox`. After any export, check the exit code, stderr and that the output file exists and is non-empty; the wrapper does exactly that.

## Visual checklist (on the exported PNG)

- [ ] No background color set; `page="0"`.
- [ ] Font sizes readable at the intended size (around 18px for documents that end up as PDF).
- [ ] Edges sit behind boxes and do not pass through boxes or icons.
- [ ] Edge labels do not overlap lines or other labels; edge ends at least 20px from labels.
- [ ] Inner elements at least 30px inside their frame; nothing overflows.
- [ ] Every element labelled; custom symbols explained in a legend.
- [ ] No decorative icons that repeat what a label already says.
