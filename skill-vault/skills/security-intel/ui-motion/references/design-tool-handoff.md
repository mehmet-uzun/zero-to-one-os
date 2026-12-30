# Motion handed over from a design tool

Use when the motion to implement comes from a design tool (through its MCP server or an export) rather than from a brief. The design tool usually exposes two things: the **structure** of the screen (layout, sizing, assets, node IDs in the markup) and the **motion data** (the inventory of animated nodes, keyframes, easing, timing, sometimes ready code snippets in CSS keyframes or the declarative library's format). They are linked by node ID, and that link is the whole workflow.

## Workflow

1. **Get the structure** for the node (reuse it if already fetched). It is the structure of record: hierarchy, sizing, styling, assets, and any motion placement markers.
2. **Get the motion data** for the same node, recursively when descendants animate. It is the source of truth for which nodes animate and for every value; a missing optional field never means "no animation".
3. **Merge by node ID.** Start from the motion inventory, not from whichever elements happen to look animated in the markup: every node in it animates. Match each to the element with the same node ID; use a fallback component ID only when the exact ID is absent (the exact ID wins, otherwise one instance's motion spreads to every instance of the component). Convert a plain element into an animated one, or wrap it, while keeping its children, classes, attributes and ID. If an animated node has no element at all, add one; if it cannot be expressed (for example an animated mask flattened into a static image), leave a `TODO` comment naming the node and say so in the summary.
4. **Apply the values verbatim.** Use the exported snippets as given (timing, easing, keyframe values, custom curves, spring approximations) instead of regenerating them from raw keyframe tracks; on conflict between structure and motion data, the motion data wins. Apply each scaling or rotating node's own `transform-origin`, nested ones included, or elements pivot from the wrong corner.
5. **Adapt to the project's stack.** Use the motion library the project already has and translate the snippet into it; CSS keyframes for non-React targets; native animation APIs for native targets, using only real APIs.
6. **Factor repeated motion.** Many nodes usually share one animation that differs only by delay, offset or target value: implement it once as a parameterised component or variant set, render from a mapped array, and keep the values in named constants. The values stay verbatim; the code stays small.
7. **Validate one animation end to end** (reload, watch a full loop, confirm each node moves when its track says) before batching the rest.

## Transforms that fight each other

- A node with a static base transform and animated transforms is split into nested elements (outer animated wrapper, static-transform element, inner node); keep that nesting, since collapsing it breaks sizing and the base transform.
- Exported transforms are absolute and already include the static base. Animate the **offset**: an animated rotation of `[45, 125, 125]` over a static `rotate(45deg)` becomes `[0, 80, 80]` on the wrapper, or the element sits at 90 degrees at rest.
- Layout transforms (centring with `translate(-50%, -50%)`) and animated transforms share the CSS `transform` property; the library's inline transform erases the layout one. Split them into a static layout wrapper and an inner animated element, or express the offset inside the animation for every keyframe.
- Layout-transparent group wrappers (`display: contents`) stay as they are for static groups; an animated group needs a real positioned wrapper, because `display: contents` cannot carry a transform.

## Do not

- Fabricate motion for nodes without motion data, or borrow easing and durations from elsewhere in the design.
- Paste the same snippet once per element.
- Skip reduced-motion handling: exported motion gets the same gate as any other (`tokens-and-recipes.md`).
