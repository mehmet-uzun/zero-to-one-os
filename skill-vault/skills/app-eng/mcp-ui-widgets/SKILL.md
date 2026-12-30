---
name: mcp-ui-widgets
description: "Add an interactive in-chat UI to an existing MCP tool: widget, form, picker, confirm dialog, chart, ui:// resource; widget vs elicitation. MCP aracına sohbet içi arayüz ekle, widget önizleme. Sunucunun kendisini yazmak için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# MCP UI widgets

An MCP app is a standard MCP server that also serves UI resources: interactive components rendered inline in the chat surface. The UI layer is additive; underneath it is still tools, resources and the same wire protocol. If the server itself does not exist yet, design it first with `mcp-server-builder`.

## When to use
- A tool needs structured input the model cannot infer, a pick from a list the model cannot rank, a confirmation for a destructive or billable action, a visual output (chart, map, diff, preview) or a live status view.
- Choosing between a widget and elicitation.
- Debugging a widget that renders blank, cannot open links or breaks only in a real host.

## When not to use
- Writing the server's tools, transport or packaging: `mcp-server-builder`.
- A tool whose text or JSON result is enough. Most tools are fine without UI; text is faster to build and faster to read.
- Connecting a server to a client, or broken connections: the MCP troubleshooting skill.
- Measuring tool quality: the `mcp-server-eval` workflow.

## Requirements
- Node.js, the official MCP SDK, the UI extension package `@modelcontextprotocol/ext-apps` (pin an exact version; see [references/versions.md](references/versions.md)), a schema library (Zod), an HTTP framework for remote servers.
- A host that renders MCP app widgets. For remote testing a local tunnel is optional; the headless JSON-RPC loop and the browser preview route below need no tunnel.
- No paid service. Version-sensitive claims live only in `references/versions.md`.

## Steps

### 1. Decide: widget or elicitation
Elicitation is spec-native, needs no UI code and works in any compliant host that advertises the capability.

| Need | Elicitation | Widget |
|---|---|---|
| Confirm yes/no | yes | overkill |
| Pick from a short enum | yes | overkill |
| Fill a flat form (name, email, date) | yes | overkill |
| Pick from a large or searchable list | no (no scroll, no search) | yes |
| Visual preview before choosing | no | yes |
| Chart, map, diff | no | yes |
| Live-updating progress | no | yes |

If elicitation covers it, use it and stop; details and the capability-check-with-fallback pattern are in [references/elicitation.md](references/elicitation.md). Hosts that support neither simply show the tool's text result, so the tool must always return meaningful text or JSON.

### 2. Find the project state first
- A `package.json` listing an MCP framework, or a file importing the server SDK exists: you are inside a server project. Do not scaffold; add the widget there.
- No server project (empty directory, greenfield): scaffold the server first (see `mcp-server-builder`), then add the widget.
- An unrelated project (for example a web app) and the user wants an MCP server: ask where to create it. Never scaffold into the root of an unrelated project.
- If the project uses a higher-level MCP framework with its own widget conventions, follow that framework's CLI and conventions instead of hand-writing boilerplate; the raw-SDK steps below apply to the plain SDK path.

### 3. Attach the widget: two separate registrations
1. The tool declares its UI through `_meta.ui.resourceUri`; its handler returns plain text or JSON (the widget's data), not HTML.
2. The resource is registered separately and serves the HTML at that `ui://` URI with the app MIME type exported by the extension package (`RESOURCE_MIME_TYPE`).

The host sees `resourceUri`, fetches the resource, renders it in an iframe sandbox and pipes the tool's result into the iframe through `ontoolresult`.

```typescript
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { registerAppTool, registerAppResource, RESOURCE_MIME_TYPE } from "@modelcontextprotocol/ext-apps/server";
import { z } from "zod";

const server = new McpServer({ name: "contacts", version: "1.0.0" });

registerAppTool(server, "pick_contact", {
  description: "Open an interactive contact picker. The user selects one contact.",
  annotations: { title: "Pick contact", readOnlyHint: true },
  inputSchema: { filter: z.string().optional().describe("Name or email prefix filter") },
  _meta: { ui: { resourceUri: "ui://widgets/contact-picker.html" } },
}, async ({ filter }) => {
  const contacts = await db.contacts.search(filter ?? "");
  return { content: [{ type: "text", text: JSON.stringify(contacts) }] };   // data, not HTML
});

registerAppResource(server, "Contact picker", "ui://widgets/contact-picker.html", {},
  async () => ({ contents: [{ uri: "ui://widgets/contact-picker.html", mimeType: RESOURCE_MIME_TYPE, text: pickerHtml }] }));
```
The `ui://` scheme is a convention; the MIME type is what makes the host render an interactive iframe instead of showing source. Confirm the helper names against the pinned package version.

### 4. Inline the browser bundle (mandatory)
The iframe CSP blocks CDN script fetches, including the transitive dependencies of an `import` from a CDN: the widget renders as a blank rectangle with no error in the host console. Inline the extension's self-contained browser build into the HTML at server start: read `@modelcontextprotocol/ext-apps/app-with-deps`, rewrite its trailing `export{...}` into `globalThis.ExtApps={...}`, and replace the `/*__EXT_APPS_BUNDLE__*/` placeholder in the widget HTML. Use the function form of `String.replace` (`() => bundle`): a plain string replacement interprets `$` sequences and corrupts the minified bundle. Code is in [references/iframe-sandbox.md](references/iframe-sandbox.md) and [references/widget-templates.md](references/widget-templates.md).

### 5. Write the widget with the `App` class
```html
<script type="module">
/*__EXT_APPS_BUNDLE__*/
const { App } = globalThis.ExtApps;
(async () => {
  const app = new App({ name: "ContactPicker", version: "1.0.0" }, {}, { autoResize: true });
  app.ontoolresult = ({ content }) => render(JSON.parse(content[0].text));   // set handlers BEFORE connect
  await app.connect();
  function onPick(c) {
    app.sendMessage({ role: "user", content: [{ type: "text", text: `Selected contact: ${c.id}` }] });
  }
})();
</script>
```
| Method | Direction | Use |
|---|---|---|
| `app.ontoolresult = fn` | host to widget | Receive the tool's return value |
| `app.ontoolinput = fn` | host to widget | Receive the arguments the model passed |
| `app.sendMessage({...})` | widget to host | Put a visible message in the conversation (a terminal user action) |
| `app.updateModelContext({...})` | widget to host | Silent context update, no chat bubble (selection, filters) |
| `app.callServerTool({name, arguments})` | widget to server | Fetch pages, details or heavy assets without the model |
| `app.openLink({url})` | widget to host | Open a URL; `window.open` and `target="_blank"` are blocked |
| `app.getHostContext()` / `app.onhostcontextchanged` | host to widget | Theme, style tokens, container size, display mode, safe-area insets |
| `app.requestDisplayMode({mode})` | widget to host | Ask for inline, picture-in-picture or fullscreen when offered |
| `app.downloadFile({name, mimeType, content})` | widget to host | Host-mediated download (base64 content) |

Full API, lifecycle and supersession: [references/apps-sdk-messages.md](references/apps-sdk-messages.md). Ready HTML for picker, confirm, progress, display-only and carousel: [references/widget-templates.md](references/widget-templates.md).

What widgets cannot do: touch the host page's DOM, cookies or storage; call arbitrary origins (route through `callServerTool`); open popups; load remote images reliably (inline them as `data:` URLs server-side); use inline event handlers, `eval` or external CSS and fonts.

### 6. Design rules that save a rewrite
- One tool, one widget, one result shape. A picker picks, a chart displays; do not build a sub-app in the iframe.
- The tool description must mention the widget ("Opens an interactive picker"): that is what makes the model reach for it instead of guessing an id.
- Widgets own their UI state (selection, filters, tabs) in the widget, not in extra tools such as `select_item` or `set_filter`.
- Display-only widgets do not wait for a user action: return the widget and a text summary in the same result so the model can keep reasoning.
- Fork the layout by item count inside the widget (`items.length === 1` detail view, more than one list or carousel); keep the tool schema flat.
- Put the model's reasoning in the payload: a short `note` per item rendered as a callout; mention the field in the tool description so it is filled.
- Normalize image shapes server-side, give image containers a fixed aspect ratio with `object-fit: contain`.
- Follow the host theme: toggle a `.dark` class from `hostContext.theme`, keep colors in CSS custom properties, set `color-scheme`, transparent background, honor `safeAreaInsets`. Disable `mix-blend-mode: multiply` in dark mode (images vanish).
- Mark widget-only helper tools (geometry, image fetchers) with `_meta.ui.visibility: ["app"]` where the host supports it, so they stay out of the model's tool list.
- Older widget instances stay mounted after a newer call; make superseded instances inert (see the lifecycle section of apps-sdk-messages.md).

### 7. Budget the payload
Hosts cap tool-result size; over the cap the host replaces your JSON with a pointer string and the widget's `JSON.parse` fails with no hint at the cause. Cap your own payload (about 130 KB), estimate size as `ceil(length / 4)` tokens, and degrade in order: full rows, then prune columns to what the widget references (including fields used only inside expressions), then drop whole rows and report `truncated`. Heavy assets go through a hidden `callServerTool` helper. See [references/payload-budgeting.md](references/payload-budgeting.md).

### 8. Test
1. Headless JSON-RPC loop: send `initialize`, `notifications/initialized`, `tools/list`, `tools/call` as lines to the server and parse the replies. Check `_meta.ui.resourceUri` on the tool and that `resources/read` of the `ui://` URI returns the app MIME type and a non-empty inlined HTML.
2. Browser preview route without a host: serve the inlined widget at a plain GET route (for example `/widget-preview`) with a fake `ExtApps` shim whose `App.connect()` fires `ontoolresult` from a `payload` query parameter, and whose `sendMessage`, `callServerTool` and `openLink` log to the console. Iterate with ordinary browser devtools. The shim is development-only: do not expose the route in production.
3. Real host: add the server to a host that renders widgets (a local tunnel for remote testing, or a stdio launch for local servers). Hosts cache UI resources: fully quit and relaunch after editing widget HTML.
4. Fallback: use a host or inspector without the apps surface and confirm the tool's text content degrades gracefully.
5. CSP debugging: open the iframe's own devtools console (switch the console context to the widget iframe); violations appear there and not in the host console.

## Verification
Done when each item has evidence:
- `tools/list` shows `_meta.ui.resourceUri` on the widget tool; `resources/read` on that URI returns the app MIME type and HTML containing the inlined bundle (no remote `<script src>`).
- The preview route renders the widget from a sample payload, in light and dark.
- A real-host run shows the widget, a click reaches the model through `sendMessage` (or `updateModelContext`), and a link opens through `openLink`.
- An oversized result produces `truncated` rather than a parse error.
- The same tool called from a host without UI support returns usable text.

## Pitfalls
- Importing the extension package from a CDN: blank iframe. Inline the bundle.
- `String.replace` with a string instead of a function when injecting the bundle.
- Setting `ontoolresult` after `await app.connect()`: the first result can be missed.
- `window.open`, `target="_blank"`, inline `onclick`, `eval`, remote images, web fonts: all blocked.
- Reading `getHostContext()` before `connect()`.
- A widget for something elicitation handles.
- Editing widget HTML and not restarting the host: stale cache.
- Returning a huge result: the widget gets a pointer string, not JSON.
- Keeping UI state in server tools.
- Exposing the preview route or an unauthenticated public endpoint without rate limits (see the optional abuse-protection note).

## References
- [references/iframe-sandbox.md](references/iframe-sandbox.md): problem and fix table, bundle inlining code, links, images, theming, debugging.
- [references/apps-sdk-messages.md](references/apps-sdk-messages.md): construction options, widget-to-host and host-to-widget calls, host context fields, progress, lifecycle, supersession, sandbox gotchas.
- [references/widget-templates.md](references/widget-templates.md): picker, confirm, progress, display-only and carousel scaffolds.
- [references/payload-budgeting.md](references/payload-budgeting.md): size caps, prune-then-truncate, heavy assets.
- [references/elicitation.md](references/elicitation.md): capability check and text fallback, schema limits, three-state response.
- [references/versions.md](references/versions.md): pinned versions and verify commands.
- Optional: [references/directory-checklist.md](references/directory-checklist.md) (public connector directory pre-flight), [references/abuse-protection.md](references/abuse-protection.md) (rate limiting an authless hosted server).
