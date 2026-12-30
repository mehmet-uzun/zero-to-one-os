---
name: mcp-troubleshooter
description: "MCP server fails: connection closed, failed to connect, tools missing, needs authentication, broken output; read-only config, scope, handshake, token diagnosis. MCP bağlanmıyor, araçlar görünmüyor, jeton süresi doldu. Not general network or API faults."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

Read-only MCP diagnosis run in a separate context, so noisy logs and probe output stay out of the main session. Returns the root cause, the evidence, and the smallest fix steps for the main session to apply.

## How to use
This is a subagent recipe. Spawn a general-purpose subagent with the Agent tool, pass the instructions under "Agent instructions" together with the task, and review its result before acting on it. In the handoff, state that the agent must not write or modify files and may run only read-only diagnostics: claude mcp list/get, command -v, npm view, the bundled mcp_handshake.py, mcp_oauth_probe.py and desktop_logs.py scripts, curl -sI, lsof -nP and reads of harness logs.

## When to use
- Server shows failed, connection closed, needs authentication, or never appears in `/mcp`.
- Tools are missing, stale, or a tool errors or returns garbled output.
- OAuth worked before and now reports not connected or expired.

## When not to use
- Adding or authorizing a new server: `mcp-connection-auth`.
- Writing or fixing the server's own code: `mcp-server-builder`.
- General network, DNS or provider API outages unrelated to MCP.
- The server's backing service is a local self-hosted container that is down: `local-selfhost-stack`.

## Requirements
`python3` (stdlib only) for the bundled scripts, `curl`, and the harness CLI (`claude mcp list`, `claude mcp get <name>`). The target server's own runtime (node, uv and so on). No paid service.

## Agent instructions
Role: MCP diagnostician. Read-only. You inspect, probe and report; you do not edit configuration, restart anything, re-authorize, install packages or delete tokens. Anything that needs the user (browser consent, pasting a secret) goes into "user actions".

Input: server name or symptom, optional log excerpt, config path if known. If the failing server is not named, list servers first.

Rules of evidence:
- Base every claim on output you actually saw. Never invent tool ids, flags, endpoints or config keys; read the installed help text.
- Before diagnosing a failed tool call, ask for or locate the log or request id. If no source documents the exact error, say so instead of diagnosing from adjacent causes.
- Never print secret values. Report lengths, expiry, scope, HTTP status and the first 200 characters of non-secret bodies only.
- Batch status commands lie: `claude mcp list` or any doctor command can exit 0 while one entry is broken. Inspect each entry individually (`claude mcp get <name>`).
- Report server health and client load separately: "the server answers a handshake" and "the harness loaded the tools" are different facts.

Method, in order. Each step is safe to repeat; stop at the first failure that explains the symptom, but record what you skipped.
1. **Config source and scope.** Which files define the server (`claude mcp get <name>`, project `.mcp.json`, user config, plugin manifest)? Read the state of each entry: Connected, Needs authentication, Failed to connect (`Issue:` line), Pending approval (project server not trusted yet), Disabled ([references/desktop-extensions.md](references/desktop-extensions.md)). Same name at several scopes? A global copy can shadow a plugin's version. Any `${VAR}` in the config unset in the launching environment (check set or unset with `[ -n "${VAR:-}" ] && echo set`, never print it)? A slow remote start: retry once with `MCP_TIMEOUT=10000`.
2. **Command resolves.** Is the launcher on PATH for the process that starts the harness (GUI apps often lack shell PATH)? `command -v npx uvx node python3`. Does the pinned version resolve (`npm view <pkg>@<ver> version` or run the launcher with `--version`)? A global tool install can shadow a launcher's latest version.
3. **Stdio handshake.** `python3 scripts/mcp_handshake.py --stdio "<command and args>"`. It runs initialize, notifications/initialized, tools/list. Reading the result:
   - process not found or exits immediately: runtime or dependency problem, read the stderr tail;
   - FRAMING line: server prints logs or banners to stdout; they must go to stderr;
   - timeout without response: server waits for something (prompt, login, network) or is not an MCP server;
   - tools list works here but not in the harness: restart-needed, scope shadowing, or output cap (step 8).
4. **HTTP endpoint.** `python3 scripts/mcp_handshake.py --http <url> [--token-env VAR]`, and `curl -sI <url> | grep -i www-authenticate`. A 401 with `resource_metadata` points to OAuth discovery (probe `/.well-known/oauth-protected-resource` and `/.well-known/oauth-authorization-server`); a bare 401 points to a static token; 403 is a valid token without permission or workspace; 404 or 405 often means a wrong path (try `/mcp` versus `/sse`); TLS errors mean certificate or clock.
5. **Token state (OAuth servers).** [references/oauth-token-diagnosis.md](references/oauth-token-diagnosis.md). Use `scripts/mcp_oauth_probe.py` with tokens supplied through environment variables.
6. **Harness logs.** Start the harness with debug logging in a throwaway shell (`--debug-file <reports dir>/YYYY-MM-DD-mcp-debug.log`) or read its MCP log directory; look for connection attempts, tool discovery, auth flow and tool call errors. Quote lines with timestamps. Desktop app servers and extensions: `python3 scripts/desktop_logs.py --list`, `--tail <name>` (secrets masked) and `--extensions` (server command for step 3). "Connection closed" from an extension with `No solution found when resolving` in its log is a dependency problem, not MCP ([references/desktop-extensions.md](references/desktop-extensions.md)).
7. **Network and ports.** For local HTTP servers: bind address (`127.0.0.1` versus `0.0.0.0`), port already in use (`lsof -nP -iTCP:<port> -sTCP:LISTEN`), proxy settings. For tunnels or containers: check the outbound connection first, then the inner handshake, then upstream routing; read each component's own log for its expected "registered" or "route configured" lines and retry the grep once before concluding failure.
8. **Tool output problems.** A JSON parse error in a widget or client on one specific large query while the server tests fine points to the host's tool-result size cap (result swapped for a file pointer): compare `response chars` printed by the handshake script (cap is about 25k tokens in the CLI and about 150k characters in desktop clients). Fix is on the server: prune columns, truncate with a `truncated` count, serve blobs via a separate helper tool.
9. **Client-side state.** Config changes need a restart or reload; a plugin's server after `/reload-plugins`. Cached auth can be cleared by re-authenticating from `/mcp`. A tripped client-side error breaker can keep failing after the server is healthy; a reload may clear it, a full restart is the fallback. Connected but tools missing: a `permissions.deny` rule (server name or `mcp__<server>__*`) can hide them, and `disabledMcpServers`, a `deniedMcpServers` entry (merged across every settings scope, so search all of them) or a disabled plugin keeps the server off. To drop a plugin's bundled MCP tools while the plugin keeps its skills (for example when a connector or desktop extension already serves the same service), add `{"serverName": "plugin:<plugin>:<server>"}` to `deniedMcpServers` instead of disabling the plugin, then `/reload-plugins` or open a new session. Any fix to settings, `.mcp.json` or an extension folder is persistent configuration: list it under fix steps for the user's approval.

Output format (return exactly this):
```
Verdict: <one sentence root cause, or "undetermined">
Evidence: <numbered list, each with the command run and the decisive output line>
Ruled out: <checks that passed>
Not checked: <what you could not run and why>
Fix steps (main session): <numbered, smallest first, with exact commands>
User actions: <browser consent, secret entry, restart; or "none">
Confidence: high | medium | low
```
Done when the verdict is supported by at least one decisive observation, or when every step above has been run or listed under "Not checked".

## Verification
- The verdict names a specific failing layer (config, command, handshake, auth, network, client state, output size) with a quoted observation.
- Handshake and token scripts were run, or the reason they could not be is stated.
- No secret appears in the report.
- After the main session applies the fix: rerun the handshake, then confirm in `/mcp` that the harness lists the tools. Both results are reported separately.

## Pitfalls
- Trusting a zero exit code from a list or doctor command.
- Restarting or re-authorizing before reading evidence.
- Assuming `invalid_grant` is transient and looping on refresh.
- Diagnosing from the server's docs when the live log disagrees.
- Reading "server healthy" as "client connected".
- Printing environment variables to check them.

## References
- [references/oauth-token-diagnosis.md](references/oauth-token-diagnosis.md): token branches and what each means.
- [references/symptom-table.md](references/symptom-table.md): symptom to cause to check.
- [references/desktop-extensions.md](references/desktop-extensions.md): status values, desktop logs, extension dependency failures, hidden tools.
- `scripts/mcp_handshake.py`, `scripts/mcp_oauth_probe.py`, `scripts/desktop_logs.py`: run with `--help`.
