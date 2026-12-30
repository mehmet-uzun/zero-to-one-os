---
name: mcp-connection-auth
description: "Connect an existing MCP server to the harness: .mcp.json scope, transport, version pin, env-var secrets, OAuth or token, headless auth, private-network access. MCP sunucusu bağla, yetkilendir. Not for building servers or diagnosing failures."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

Connect an existing MCP server to the harness and authorize it without leaking secrets, drifting versions or widening exposure.

## When to use
- Adding a server to `.mcp.json`, a plugin, or user config; choosing scope and transport.
- Supplying a token, API key or OAuth login; authorizing on a headless or remote host.
- Pinning a package launcher version; pre-allowing specific MCP tools in a command or agent.
- Making a local server reachable from the user's other devices.

## When not to use
- Server fails to connect, tools missing, auth expired: use `mcp-troubleshooter`.
- Writing a new MCP server or app: use `mcp-server-builder`.
- Rules for calling tools once connected: `rules/mcp-tool-use-rules.md`.

## Requirements
Nothing paid is required. The target server may need its own token or OAuth support. A private mesh VPN, tunnel, container and an ad-hoc MCP CLI caller are optional paths. Check available transports and flags against the installed harness version (`claude mcp add --help`).

## Steps
1. **Classify the server.** Local process (stdio), hosted (streamable HTTP; SSE is the legacy transport, use it only when the server offers nothing else), or a plugin-bundled server. Note what data it can reach and whether that data leaves the machine.
2. **Pick scope.**

   | Scope | Where | Use for |
   |---|---|---|
   | local | per-user, per-project, not shared | personal experiments, secrets |
   | project | `.mcp.json` committed | team-shared servers, no secrets inline |
   | user | all projects of one user | general utilities |
   | plugin | `.mcp.json` at plugin root, or inline `mcpServers` in `plugin.json` | servers shipped with a plugin; the dedicated file is easier to maintain |

   A same-named server at several scopes shadows another; run `claude mcp list` before adding and remove stale copies (a global copy can hide a plugin's version).
3. **Write the config** with a pinned launcher and env-var secrets (see Config patterns). Use `${CLAUDE_PLUGIN_ROOT}` for plugin paths, never absolute personal paths. HTTPS/WSS only for remote URLs.
4. **Supply credentials without seeing them.** Never ask for the secret in chat and never echo it. Create a placeholder env file, have the user fill it, then validate by pattern without printing (`scripts/check_env_file.sh`). Details in [references/secrets.md](references/secrets.md).
5. **Authorize.**
   - Static token: header or env var as in Config patterns.
   - OAuth on a local machine: let the harness run its flow (`/mcp`, authenticate), then confirm the server shows connected.
   - OAuth on a headless or remote host: [references/headless-oauth.md](references/headless-oauth.md). Order: built-in paste or port-forward first, then manual discovery and PKCE.
   - If the provider revokes sessions repeatedly and offers a restricted static key, prefer the key for unattended use.
6. **Pre-allow tools narrowly.** In command or agent frontmatter list exact names, format `mcp__plugin_<plugin>_<server>__<tool>` for plugin servers (`mcp__<server>__<tool>` otherwise). Avoid `mcp__...__*`.
7. **Restart and smoke-test.** Config changes need a restart or reload. Run `/mcp`, confirm tools appear, call one read-only tool. Do not claim "connected" from a config edit alone.
8. **Register the server** in `mcp-registry.json` (create if absent) with: name, scope (local or cloud, by where the data goes), official or third-party, data class. Security gates read this file.
9. **Remote exposure of your own server** (other devices, cloud agents): [references/remote-access.md](references/remote-access.md). Default to a private network; public exposure is a separate, explicitly approved step.
10. **Messaging channel bridges** (chat apps feeding the session): [references/channel-bridge.md](references/channel-bridge.md).

## Config patterns
Stdio, version pinned (the launcher argument carries an exact version, so a later upstream release cannot silently change what runs):
```json
{"mcpServers": {"acme-docs": {"command": "npx", "args": ["-y", "@acme/docs-mcp@1.4.2"], "env": {"ACME_LOG": "info"}}}}
```
Hosted HTTP with an optional key. `${VAR:-}` expands to empty when unset, so the header is blank and the server runs anonymously with lower limits:
```json
{"mcpServers": {"acme-remote": {"type": "http", "url": "https://mcp.acme.example/mcp", "headers": {"Authorization": "Bearer ${ACME_API_KEY:-}"}}}}
```
Required token, no default: `"Authorization": "Bearer ${ACME_API_KEY}"`. The server fails to load when the variable is unset, which is the point.

Dynamic or short-lived header (JWT, HMAC) via a helper that prints a JSON object of headers to stdout:
```json
{"mcpServers": {"acme-signed": {"type": "http", "url": "https://api.acme.example/mcp", "headersHelper": "${CLAUDE_PLUGIN_ROOT}/scripts/get-headers.sh"}}}
```
```bash
#!/bin/bash
# Reads the signing key from the environment; prints only the header JSON.
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
SIG=$(printf '%s' "$TS" | openssl dgst -sha256 -hmac "$ACME_SIGNING_KEY" | awk '{print $NF}')
printf '{"X-Timestamp":"%s","X-Signature":"%s"}\n' "$TS" "$SIG"
```
Per-user or per-request identity in a gateway you operate: map the caller to a credential header on every call, merge header names case-insensitively (a static `authorization` and an injected `Authorization` must not both be sent), validate the final value has no line break, surrounding whitespace or non-ASCII before the transport sees it, and never put the value into an error that reaches the model.

Context saving: for a server used rarely, skip the permanent install and call it ad hoc from the shell with an MCP CLI caller (`npx mcporter call <url-or-stdio-command> tool key=value --output json`). Its tool schemas then stay out of every prompt.

## Verification
- `claude mcp list` (or `/mcp`) shows the server connected at the intended scope, once.
- One read-only tool call returns real data.
- `git diff` of the config shows only `${VAR}` references, no secret value.
- For own-server exposure: server health and "client actually loaded the tools" reported as two separate results.

## Pitfalls
- Hardcoded token in `.mcp.json`, committed to git.
- Unpinned `npx -y pkg` (supply-chain drift) or `@latest`.
- Wildcard tool pre-allow.
- `http://`, or an unauthenticated server bound to `0.0.0.0`. Bind local servers to loopback, give a container a single read-only mount, never open HTTP without auth.
- Callback URLs, codes, tokens or client secrets pasted into chat or into tool input.
- Treating "callback received" as "token stored".
- Forgetting to restart after editing config.
- Adding a cloud-scoped server without noting that the data leaves the machine.

## References
- [references/secrets.md](references/secrets.md): placeholder env file, stdin credentials, redaction.
- [references/headless-oauth.md](references/headless-oauth.md): OAuth without a local browser.
- [references/remote-access.md](references/remote-access.md): reaching your own server from other devices.
- [references/channel-bridge.md](references/channel-bridge.md): chat bridge access control.
