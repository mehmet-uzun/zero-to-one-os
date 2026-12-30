# Coordinates, canvases, waiting and read-back

Use only when the accessibility tree cannot name the target (games, custom-drawn canvases, remote desktops, canvas overlays) or you must verify a visual state the tree does not expose.

## 1. Calibrate once before the first click

Screenshot pixels and click points are often different spaces: on high-DPI displays the screenshot is 2x to 3x the logical points the click API takes. Divide the screenshot width by the screen's logical width and divide every box by that ratio. Skipping this puts every click at half or double distance and looks like bad grounding. Derive the ratio from the actual sizes, never assume 2x. Some routes use window-screenshot pixels, others global screen points: read the tool descriptor.

## 2. Tree first, vision second

Take coordinates and state from the UI tree when one exists: it is exact and carries enabled, checked and focused flags. Use visual locating only when there is no tree, the element is missing from it, or the state is purely visual.

- Click the center of a box, not an edge: boxes from visual grounding are not pixel-exact at the edges.
- Tiny targets (checkboxes, close buttons): locate the containing block first, then the target inside it.
- Elements that never move (toolbar buttons, sidebar links): record a table of label and center once, and click from the table. Invalidate the whole table on window resize, navigation to another view, or scroll.

## 3. Canvas and document editors: transform calibration

Placing items by pixel into a canvas or document editor needs a screen-to-document transform per axis: `screen = origin + scale * document`.

1. Establish the same anchor (for example an item's top-left corner) in both systems. An arbitrary drop point is not a reference.
2. If origin and scale are both unknown, take two references with different document coordinates on that axis: `scale = (s2 - s1) / (d2 - d1)`, `origin = s1 - scale * d1`. One point cannot solve both. Two points with the same x cannot give the x scale, even if their y differs.
3. Check a third independent reference against a tolerance you can name in the app's units. If the tolerance is unknown or exceeded, stop.
4. Stop on rotation or shear: do not guess a transform. Stop on zero, negative or non-finite scale.
5. Target document coordinates are `(screen - origin) / scale`. Re-calibrate after any zoom, scroll, page change or layout change.
6. Whenever the app offers numeric position fields, type the numbers instead of dragging: select the field, type the integer, tab out.

Worked example: document 100 and 300 map to screen 250 and 650, so scale is 2 and origin is 50, and document 200 predicts screen 450. Confirm with an independent reference.

## 4. One screenshot per action

Every action invalidates the current screenshot: menus open, focus moves, content loads, scrolling invalidates every box. Never chain several clicks on one stale image.

## 5. Waiting

Loading is asynchronous. Re-capture until two consecutive captures stop differing (an image diff near zero), instead of one fixed sleep.

## 6. Read-back and surprises

- After typing, read the field back (zoom into its box or read its value in the tree): focus loss eats keystrokes silently.
- Verify as a question about the expected state ("is the settings dialog open?"), not as a general description.
- A screen the task did not predict (error dialog, permission prompt, login wall) is a stop-and-report.
- When the expected change is small (a toggle, one badge), diff the before and after images first (`screen-image-analysis`), then read the changed region.

## 7. Labelling located elements

Mark located elements with short numbered boxes and refer to them by id in later steps (see `scripts/annotate_boxes.py` in `screen-image-analysis`). Keep only the latest capture in context.

## Future option

For apps with no accessibility tree, a local screen-parsing model that returns boxes with ids can serve as an optional element source. Keep it local and optional; do not depend on it.
