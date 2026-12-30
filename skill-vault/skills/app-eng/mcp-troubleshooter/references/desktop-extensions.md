# Desktop app logs and extensions (MCPB/DXT)

Read-only checks for MCP servers that run inside the desktop app, either as configured servers or as installed extensions (MCPB, formerly DXT bundles). Use `scripts/desktop_logs.py`; it finds the directories per platform (or from the profile keys `mcp.desktop_log_dir` and `mcp.extensions_dir`), masks secret-shaped values and writes nothing.

```bash
python3 scripts/desktop_logs.py --list                 # mcp.log and mcp-server-<name>.log
python3 scripts/desktop_logs.py --tail <name> -n 80    # last lines of one server's log
python3 scripts/desktop_logs.py --extensions           # installed extensions and their server command
```

| Platform | Logs | Extensions |
|---|---|---|
| macOS | `~/Library/Logs/Claude` | `~/Library/Application Support/Claude/Claude Extensions` |
| Windows (not verified, outside v1) | `%APPDATA%\Claude\logs` | `%APPDATA%\Claude\Claude Extensions` |
| Linux | no official desktop app: pass `--root` | `--ext-root` |

## Status values in the CLI

`claude mcp list` shows one state per server; `claude mcp get <name>` adds an `Issue:` line with the detail.

| State | Meaning | Next step |
|---|---|---|
| Connected | handshake done | tools missing: section "Connected but no tools" |
| Needs authentication | OAuth not completed or expired | the user re-authenticates from `/mcp` (a claude.ai connector from the connector settings); never ask for a token or code |
| Failed to connect | start or handshake failed | the `Issue:` text (HTTP code, server message), then steps 2-4 of the method |
| Pending approval | a project `.mcp.json` server not yet trusted | the user opens a session in that directory and accepts the trust prompt |
| Disabled | turned off by the user | re-enable from `/mcp` |

Also read the warning lines: leading or trailing whitespace in a value, the same server name defined at several scopes with different endpoints, a missing environment variable.

## Remote server timeouts and debug trace

- Start-up timeout: retry once with a longer limit, `MCP_TIMEOUT=10000 claude` (milliseconds).
- Full trace: the user starts `claude --debug-file <dir>/YYYY-MM-DD-mcp-debug.log` in a terminal, with `<dir>` = `paths.reports_dir` from the profile, else the temporary directory. Search the file for the server name.

## "Connection closed" from an extension: dependency resolution

The most common real cause is not MCP at all: the extension's Python or Node dependencies no longer resolve. A package version that existed at install time can be withdrawn from the index later; every launch then fails before the server starts. Lesson recorded on 2026-08-19.

Signals in the extension's log: `No solution found when resolving dependencies`, `Because <pkg>==<version> was yanked`, `ERR_MODULE_NOT_FOUND`, `ModuleNotFoundError`.

1. `--extensions` lists the folder, the server command from `manifest.json` and the dependency files.
2. Find the broken requirement in `pyproject.toml` (or `requirements.txt`, `package.json`). Often a placeholder or renamed package was pinned instead of the real one.
3. Run the handshake by hand with the manifest's command: `python3 scripts/mcp_handshake.py --stdio "<command from --extensions>"`. Use the runtime version the manifest names, not a fixed one.
4. Editing a file inside the extension folder is a persistent change to installed software: give the main session the exact diff, the user approves it (`approval_gates.G4_persistent_config`). An extension update overwrites the patch; say so in the fix steps.

Other local causes:
- `command not found` / `ENOENT`: the launcher (`npx`, `uvx`, `python`) is not on the desktop app's PATH; an absolute path in the config fixes it.
- An unpinned version (`@latest`) pulls a broken release at every launch: pin it.
- Stdio servers do not reconnect by themselves: after a fix, reconnect from `/mcp` or restart the session.

## Connected but no tools

- `/mcp` shows the tool count; "tools capability but no tools" points at the server.
- A permission rule can hide tools: search the user and project settings for `permissions.deny` entries with the server name or an `mcp__<server>__*` glob.
- `disabledMcpServers` (or `enabledMcpjsonServers`) in project settings, or a disabled plugin in `enabledPlugins`, keeps a server off.
- A `deniedMcpServers` entry keeps a server off too; the list is merged across every settings scope, and a plugin server is named `plugin:<plugin>:<server>` there.
- A plugin's MCP server: check that the plugin is enabled (`claude plugin list`), then `/reload-plugins`.

## Local backing services

If the MCP server talks to a self-hosted service on loopback (search, crawl, tracing, automation), check that service first: `local-selfhost-stack` (`selfhost_probe.py status`, services from `selfhost.services[]`).

## Lessons

A new root cause that can recur becomes one candidate for the lesson queue through `z2o-os:lesson-capture` (`queues.lessons`); never write rules directly.
