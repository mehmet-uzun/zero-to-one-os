---
description: "Live board of agent sessions (local agenttrail Map): trail on [repo] | off | status | open"
argument-hint: "on [repo] | off | status | open"
disable-model-invocation: true
---

# Trail: watch live agent sessions

Request: `$ARGUMENTS` (empty means `status`).

The z2o-os plugin forwards Claude Code hook events (session start and stop, each tool call, todos, subagents) to a local agenttrail Map daemon so the user can watch what every session and subagent is doing on one board at `http://127.0.0.1:<port>`. Its hooks do nothing while the `trail` flag is off. The board is local only: the daemon binds 127.0.0.1, rejects foreign Host and Origin headers, and never writes into the watched repo.

## Locate the scripts

- Flag: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/toggle/toggle.py"` (this plugin). If the variable is not expanded, glob `**/scripts/toggle/toggle.py`.
- Daemon control: `trailctl.py` from the z2o-os plugin. Glob `**/z2o-os/**/scripts/trailctl.py` under `~/.claude/plugins/cache`, or `plugins/trail/scripts/trailctl.py` in a repository checkout. Write the full path in every call.

## Steps

1. Isolated workspaces (`~/.claude/master-local/isolated-dirs.txt`, `AM_ISOLATED_DIRS`) mean no data leaves them for a third-party service. The board is local (127.0.0.1), so trail works there by default (`trail.izole_ok` on). Only when `toggle.py status trail` shows `"izole_ok": false` and the session cwd is an isolated workspace: stop, tell the user trail is off there (`/z2o-commands:toggle set trail izole_ok on` turns it back on) and run nothing; trailctl then refuses such paths (exit 3) and the hooks never forward from them. A changed `izole_ok` reaches a running daemon after `off` and `on`.
2. `on [repo]`:
   1. `toggle.py on trail`
   2. `trailctl.py start [repo]` (default: git root of the session cwd). Each watched repo gets its own daemon on ports 5330-5344; run `on <other repo>` to add another. Sessions are shown only while their cwd lies inside a started repo.
   3. Reply with the URL it printed and one line: hooks forward from the next tool call, no restart needed.
3. `off`: `trailctl.py stop` (stops every daemon trailctl started), then `toggle.py off trail`.
4. `status`: `toggle.py status trail` and `trailctl.py status`. A `stale` row means the daemon died; `trailctl.py stop <repo>` clears it.
5. `open`: `trailctl.py open [repo]` prints the URL(s). Give the user the link; do not try to launch a browser from the sandbox.

## Sandbox and errors

- Both scripts write under `~/.claude/master-local/` and the daemon must outlive the shell. Inside the Bash sandbox the write fails with "Operation not permitted", a daemon started there dies when the command ends, file activity is not watched, and `stop` cannot signal it. Run `toggle.py` and `trailctl.py start|stop` outside the sandbox (the user approves the prompt).
- Exit 4: Node.js 20+ is missing; tell the user to install it. The vendored Map has no npm dependencies, so nothing else is installed.
- Exit 5: show the log path trailctl printed and its last lines.
- "another agenttrail instance already serves" means an upstream `npx agenttrail` is running for that repo; it lacks the security patches. Suggest stopping it.

## Reply

One line per daemon: state, URL, repo. Never claim the board shows events unless `trailctl.py status` lists it as `live`.
