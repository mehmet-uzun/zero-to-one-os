# Symptom to cause to check

Work top to bottom within a symptom; each check is read-only.

| Symptom | Likely cause | Check |
|---|---|---|
| `Connection closed` right after start (stdio) | process exits: missing runtime, bad args, missing env var, crash | `scripts/mcp_handshake.py --stdio ...`, read stderr tail |
| `Failed to connect`, command not found | launcher not on the harness's PATH (GUI launch lacks shell PATH) | `command -v <launcher>` in the same environment; use an absolute path in config |
| Hangs then times out | server waits on stdin prompt, login, network, or is not an MCP server | handshake with `--timeout 10`; run the command by hand |
| JSON parse errors on first message | server writes logs or banners to stdout | handshake prints a FRAMING line; move logging to stderr |
| Server absent from `/mcp` | config not loaded: wrong scope or file, JSON error, plugin disabled, restart pending | `claude mcp get <name>`, `python3 -m json.tool` on the config, restart |
| Server present but old behaviour or old version | same name at another scope shadows it; launcher cache; global tool install shadowing the launcher | `claude mcp list`, remove stale scope; clear launcher cache; check for a global install |
| Needs authentication | OAuth not completed or expired; token env var unset | `www-authenticate` header from `curl -sI <url>`; token probe |
| 401 even with a token | wrong header format (missing `Bearer `), expired, wrong workspace or audience | handshake `--token-env`; check header spelling and `resource` |
| 403 | valid token, missing scope or role, or CDN user-agent block | compare with a different user agent; check granted scope |
| 404 or 405 on connect | wrong path (`/mcp` vs `/sse`), wrong transport type in config | try both paths; check config `type` |
| Auth loop in browser | redirect URI mismatch, headless host, cached bad state | headless OAuth reference in `mcp-connection-auth`; clear cached auth and retry once |
| Tools list empty or tools missing | server loaded but listing failed, tool names changed, reload pending | handshake `tools/list`; restart; check pre-allow names match exactly |
| Tool call works in server test but errors in harness | pre-allow name mismatch, permission prompt denied, input schema differences | exact tool name from `tools/list`; permission settings |
| Garbled or "Bad payload" output only for big queries | result over host size cap, replaced by a file pointer | `response chars` from handshake; shrink server output |
| Works on one machine only | environment variable, PATH or token store differs | compare env presence (set/unset) on both |
| Local HTTP server unreachable | bound to a different interface, port taken, firewall | bind address; `lsof -nP -iTCP:<port> -sTCP:LISTEN` |
| Tunnel or container route returns 502 or "no route" | upstream not private or not reachable, route table missing a host, proxy did not reload config | each component's log; restart the proxy after config edits (many do not hot-reload) |
| Intermittent "server unreachable" after earlier failures | client error breaker tripped | reload, then restart if still failing |
| Local health check passes but client shows no tools | server healthy is not client loaded | report both; verify inside the client |
| Extension: `Connection closed` at every launch | dependency no longer resolves (withdrawn package version, wrong package name): `No solution found when resolving` in its log | `scripts/desktop_logs.py --tail <name>`; `--extensions` for the manifest command; handshake by hand |
| `Pending approval` in `claude mcp list` | project `.mcp.json` server not trusted yet | the user opens a session in that directory and accepts the trust prompt |
| Connected, but some or all tools absent | a `permissions.deny` rule (server name or `mcp__<server>__*` glob), `disabledMcpServers`, a `deniedMcpServers` entry (plugin servers as `plugin:<plugin>:<server>`), or the plugin disabled | search every settings scope (user, project, local, managed) for the server name, since `deniedMcpServers` is merged across all of them; `claude plugin list`, then `/reload-plugins` |
| Remote server times out at start only | start-up slower than the client's limit | retry once with `MCP_TIMEOUT=10000`; then the debug trace (`--debug-file`) |

Escalation: if two read-only passes explain nothing, return "undetermined" with the full not-checked list instead of guessing.
