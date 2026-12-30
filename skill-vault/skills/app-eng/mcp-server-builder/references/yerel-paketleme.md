# Local bundle packaging (MCPB)

An MCPB bundle is a local MCP server packaged with its runtime: the user installs one file and it runs without Node, Python or any toolchain. It is the sanctioned way to distribute local servers.

Do NOT package when the server only calls a cloud API. That is a remote server wearing a bundle costume: the user gains nothing from running it locally and you take on local-security burden for no reason. Make it a remote streamable-HTTP server instead.

Package when the server must run on the user's machine: local files, a desktop app, localhost services, OS-level APIs, hardware.

## What a bundle contains

```
my-server.mcpb           (zip archive)
  manifest.json          identity, entry point, config schema, compatibility
  server/                your server code
    index.js
    node_modules/        bundled dependencies (or vendored)
  icon.png
```
The host reads `manifest.json`, launches `server.mcp_config.command` as a stdio MCP server and pipes messages. The server code is an ordinary stdio server; only the packaging differs.

## Manifest (schema v0.4; see versions.md)

```json
{
  "$schema": "https://raw.githubusercontent.com/anthropics/mcpb/main/schemas/mcpb-manifest-v0.4.schema.json",
  "manifest_version": "0.4",
  "name": "local-files",
  "version": "0.1.0",
  "description": "Read, search and list files on the local filesystem.",
  "author": { "name": "Your Name" },
  "server": {
    "type": "node",
    "entry_point": "server/index.js",
    "mcp_config": {
      "command": "node",
      "args": ["${__dirname}/server/index.js"],
      "env": { "ROOT_DIR": "${user_config.rootDir}" }
    }
  },
  "user_config": {
    "rootDir": {
      "type": "directory",
      "title": "Root directory",
      "description": "Directory to expose.",
      "default": "${HOME}/Documents",
      "required": true
    }
  },
  "compatibility": { "platforms": ["darwin", "win32", "linux"], "runtimes": { "node": ">=20" } }
}
```

Fields:
- Required top level: `manifest_version`, `name` (lowercase, hyphens), `version` (semver of your package), `description`, `author` (`{name, email?, url?}`), `server`.
- Optional: `display_name`, `long_description`, `icon`/`icons`, `homepage`, `repository`, `documentation`, `support`, `license` (SPDX), `keywords`, `tools`/`prompts` (marketplace display only, not enforced), `tools_generated`/`prompts_generated`, `screenshots`, `localization`, `privacy_policies`.
- `server.type`: `node`, `python` or `binary` (informational). The real launch comes from `mcp_config`: `command`, `args` (use `${__dirname}` for bundle-relative paths), `env`.
- Substitutions work in `args` and `env` only: `${__dirname}`, `${user_config.<key>}`, `${HOME}`.
- No automatic environment prefix: the variable names your server reads are exactly the keys in `mcp_config.env`.
- `user_config` field: `type` (`string`, `number`, `boolean`, `directory`, `file`), `title`, `description` (all required), `default`, `required`, `sensitive` (stored in the OS keychain, masked in UI; the field is `sensitive`, not `secret`), `multiple`, `min`/`max`. Prefer `directory` and `file` types: they render native pickers.
- `compatibility`: host version range, `platforms` subset of `darwin`, `win32`, `linux`, `runtimes` such as `{"node": ">=20"}`.
- The schema rejects unknown keys. There is no `permissions` block, no `entry` field (it is `server.entry_point`), and no minimum-host field outside `compatibility`.

## No sandbox: security is yours

The manifest cannot scope filesystem, network or process access. Every path must be validated, every spawn allowlisted, in your handlers. Read [yerel-guvenlik.md](yerel-guvenlik.md) before shipping; it is mandatory, not optional.

Before hardcoding a root from the config env var, check whether the client supports `roots/list` (same file).

## Build pipeline

Node:
```bash
npm install
npx esbuild src/index.ts --bundle --platform=node --outfile=server/index.js
# or copy node_modules wholesale if native dependencies resist bundling
npx @anthropic-ai/mcpb pack
```
Python:
```bash
pip install -t server/vendor -r requirements.txt
npx @anthropic-ai/mcpb pack
```
Vendor dependencies into a subdirectory and prepend it to `sys.path` in the entry script. Native extensions (numpy and similar) must be built per target platform; avoid them when you can.

`pack` zips the directory and validates `manifest.json` against the schema.

## Test and sign

```bash
npx @anthropic-ai/mcpb init                          # interactive manifest creation (first time)
npx @modelcontextprotocol/inspector node server/index.js   # run over stdio and poke it
npx @anthropic-ai/mcpb validate
npx @anthropic-ai/mcpb pack
npx @anthropic-ai/mcpb sign dist/local-files.mcpb    # optional, for distribution
```
Install by opening the file in a bundle-capable desktop host.

Test on a clean machine without your development toolchain before shipping. "Works on my machine" failures almost always trace to a dependency that was not actually bundled.

## Bundles with UI widgets

The widget mechanism is transport-agnostic: a bundle can serve UI resources like a remote server (a file picker that browses the real disk, a dialog that controls a native app). Authoring is covered by `mcp-ui-widgets`; only where the server runs differs.
