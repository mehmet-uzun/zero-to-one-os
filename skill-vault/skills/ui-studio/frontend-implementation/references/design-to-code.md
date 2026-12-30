# Design to code

Turning a mockup, screenshot or design-tool frame into production code. A design-tool MCP server is optional (some plans need a paid seat); the rules below apply with or without it.

## Inputs

- **Screenshot or image only**: it is the visual target. Measure spacing, sizes and colors from it, then map them to the project's existing tokens; ask for exact values when the mapping is ambiguous.
- **Design-tool frame with an MCP server**: request the node's design context and a screenshot in the first call. If no screenshot comes back, request one before editing.
- **Large or sparse responses**: when the tool flags a response as sparse or the node is big, fetch the node's metadata map first, match its child node ids to the screenshot, then request the visible children in one parallel batch. Implement only from these high-fidelity responses.
- Pass the target language and framework to the tool when it accepts them (for example a native UI framework instead of web markup).

## Rules

1. **The screenshot is the target, never an asset.** Do not embed the design screenshot in the code.
2. **Adapt to the project.** Inspect likely project paths and the installed design library first. Generated code from the tool is a high-fidelity, non-interactive prototype: translate absolute positioning into the project's layout system (flex, grid, stacks) unless the design truly needs fixed positioning; decide which parts are interactive and implement them as real controls.
3. **Reuse before recreating.** Use existing components, tokens and assets that match; extend them only when they cannot express the design. Where the design tool maps a node to a code component (code-connect style mappings), use that component at that node even if wiring it takes more effort.
4. **Tokens, not literals.** Map colors, spacing, radii and type to the project's tokens. Hex values only where no token exists, and then propose a token.
5. **Assets are exact.** Every visible static image or SVG goes in the same position as in the design, using an exact match from the codebase when one exists. Never omit, redraw, crop, recolor, inline path data from, or substitute an asset. Keep data-driven imagery dynamic. Do not override an SVG's root `width`/`height`; avoid blanket `100% x 100%` sizing.
6. **No temporary URLs.** Download every static asset the way the tool's response describes; no references to temporary design-tool asset URLs remain in code. Inspect only metadata or dimensions of assets, not their bytes.
7. **Platform patterns over literal layers.** Recognize system patterns (navigation bar with back chevron, tab bar, list rows) and use the platform's components rather than rebuilding them from primitives.

## Verification

- Verify only the requested screen or component; note, do not fix, pre-existing mismatches outside scope.
- For every visible static asset check four things: a non-empty local file, the correct design slot, the callsite, and the effective rendered size and aspect ratio. One substituted or misproportioned asset fails the task.
- Render the result (dev server or story) and compare it with the screenshot at the design's viewport size; hand over to `ui-design-reviewer` for a screenshot-backed review.
- Interactive parts work with keyboard and pointer; states the static design omits (hover, focus, disabled, loading, empty, error) exist and use the same tokens.
