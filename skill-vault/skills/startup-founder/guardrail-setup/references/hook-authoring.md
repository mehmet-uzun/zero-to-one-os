# Writing a custom hook

Use a command hook when the decision depends on context a static rule cannot see: parsed arguments, the current branch, a state file, the time. For a plain pattern use a guard rule; for a hard allow or deny use a permission rule.

## Where hooks live

| Location | Scope | Shared |
|---|---|---|
| `~/.claude/settings.json` | all your projects | no |
| `.claude/settings.json` | this project | yes, committed |
| `.claude/settings.local.json` | this project | no (gitignored) |
| plugin `hooks/hooks.json` | while the plugin is enabled | with the plugin |
| skill frontmatter `hooks:` | rest of the session after the skill runs | with the skill |
| subagent frontmatter `hooks:` | while that subagent runs | with the agent |

Settings files use `{"hooks": {...}}` inside the settings object; a plugin's `hooks/hooks.json` uses the same `{"hooks": {...}}` wrapper plus an optional `description`. Hooks from all levels are merged, not replaced. Edits to settings files are normally picked up by the file watcher; check with `/hooks` (read-only browser that shows each hook's source) and restart if a new hook does not appear. Hooks from settings run only after the folder's workspace trust is accepted.

## Shape

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/block-prod-db.py",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

- **Event**: the lifecycle point. Gates use `PreToolUse` (can allow, deny, ask, defer). Others that can block: `UserPromptSubmit`, `Stop`, `SubagentStop`, `PreCompact`, `ConfigChange`, `PostToolBatch`, `TaskCreated`, `TaskCompleted`. `PostToolUse` cannot undo the call; it can only feed back.
- **Matcher**: for tool events, the tool name. Only letters, digits, `_`, `-`, spaces, `,` and `|` means exact names (`Edit|Write`); anything else is an unanchored regex (`^Notebook`, `mcp__github__.*`). A bare `mcp__github` is an exact name and matches nothing. `UserPromptSubmit`, `Stop`, `PostToolBatch` and a few others have no matcher support; a matcher there is ignored.
- **`if`** (tool events only): one permission rule such as `Bash(git push *)` or `Edit(*.ts)` that narrows when the handler runs. It is best-effort; when Claude Code cannot tell what a Bash command runs, the hook runs anyway. Never rely on `if` for enforcement; use permission rules for that.
- **Handler types**: `command` (script, stdin JSON), `http` (POST to a URL), `mcp_tool` (call a connected MCP tool), `prompt` (one model call), `agent` (a subagent with tools, experimental). `prompt` and `agent` cost a model call on every matching event and are slow: use them only for semantic judgements a script cannot make.
- **Timeout**: seconds. A `PreToolUse` command hook that times out does **not** block; the call continues through the normal permission flow. Keep gates well under a second.
- **`async: true`** (command only): runs in the background and cannot decide anything. Never use it on a gate. **`asyncRewake: true`**: background, and wakes the model with the output if the hook exits 2; good for long checks after a commit.
- **`once: true`**: removes the hook after its first successful run. Honored only in skill frontmatter.
- **Placeholders**: `${CLAUDE_PROJECT_DIR}`, `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`. In shell form, wrap them in double quotes. With `"args": [...]` the command runs in exec form without a shell.

## Input

The hook reads one JSON object on stdin. Common fields: `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`; inside a subagent also `agent_id`, `agent_type`. Tool events add `tool_name`, `tool_input`, `tool_use_id`; `PostToolUse` adds `tool_response`. `UserPromptSubmit` has `prompt`. `Stop` has `stop_hook_active` and `last_assistant_message`. File tools' `file_path` is always absolute.

## Output: exit codes and JSON

| What the hook does | Effect |
|---|---|
| exit 0, no output | no decision; normal permission flow |
| exit 0, JSON on stdout | JSON fields decide |
| exit 2 | blocks on events that can block; stderr is the reason the model sees. JSON cannot override it |
| exit 1 or any other code | **non-blocking error**: the action proceeds |
| script missing / not executable | non-blocking error: the gate is silently off |
| timeout | output discarded; `PreToolUse` does not block |

`PreToolUse` decision, printed to stdout with exit 0:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Writes to the production database go through the migration runner."
  }
}
```

- `permissionDecision`: `allow`, `deny`, `ask` or `defer`. Precedence across hooks: deny > defer > ask > allow.
- The reason is shown to the model on `deny` and to the user on `ask`/`allow`.
- The decision must sit inside `hookSpecificOutput` with `hookEventName`. A top-level `decision` on `PreToolUse` is the deprecated form.
- `allow` from a hook never overrides a deny or ask **permission rule**; a hook's exit 2 blocks even when an allow rule matches.
- Other blocking events use top-level `{"decision": "block", "reason": "..."}` (`Stop`, `SubagentStop`, `UserPromptSubmit`, `PostToolUse` feedback).
- `additionalContext` inside `hookSpecificOutput` adds a note for the model; write it as facts, not as commands.
- Only stdout is parsed. JSON printed to stderr is never read; a shell profile that prints on startup breaks parsing.
- `Stop` hooks must check `stop_hook_active` to avoid blocking forever; Claude Code ends the turn after 8 consecutive blocks anyway.

## Fail-open or fail-closed: decide on purpose

- **Advisory hooks** (warnings, reminders, logging): fail open. On any error, exit 0 silently.
- **Policy gates**: if the input cannot be parsed or a helper is missing, return `ask` (or `deny` for unattended runs) instead of silently allowing. Write the choice in the script header.
- Test both with `test_hook.py run --malformed`.

## Script rules

- Read stdin once, parse JSON, decide, print at most one JSON object, exit.
- Finish under 500 ms. No network calls. No sleeps or loops waiting for something.
- Never read secret files or print secrets in reasons.
- Normalize paths before comparing (`file_path.replace("\\", "/")`), resolve symlinks for boundary checks, match path segments rather than prefixes.
- Use `$CLAUDE_PROJECT_DIR` or the input's `cwd`, never a hard-coded home path.
- Keep a short header: what it blocks, why, fail-open or fail-closed, how to test.

### Template (Python)

```python
#!/usr/bin/env python3
"""PreToolUse gate: deny Bash commands that touch the production database.
Fail mode: closed (ask) when the input cannot be parsed.
Test: test_hook.py run --cmd "python3 .claude/hooks/block-prod-db.py" --sample PreToolUse:Bash --set command="psql $PROD_URL" --expect deny
"""
import json
import re
import sys


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason}}))
    sys.exit(0)


try:
    data = json.load(sys.stdin)
except Exception:
    decide("ask", "Guard could not read the tool input; confirm this call manually.")

command = (data.get("tool_input") or {}).get("command", "")
if re.search(r"\$PROD_(DB_)?URL|prod-db\.internal", command):
    decide("deny", "Production database access goes through the migration runner, not ad-hoc commands.")
sys.exit(0)
```

### Template (bash, needs jq)

```bash
#!/usr/bin/env bash
# PreToolUse gate: block git push to the release branch. Fail mode: open.
input=$(cat) || exit 0
cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null) || exit 0
case "$cmd" in
  *"git push"*" release"*)
    echo "Pushes to release go through the release pipeline." >&2
    exit 2 ;;
esac
exit 0
```

## Temporary activation with a flag file

A hook can act only while a flag file exists (or only while it does not):

```bash
[ -f "$CLAUDE_PROJECT_DIR/.claude/.strict-mode" ] || exit 0
```

For an approval window ("allow review actions only while the window is open"):

- Only the user creates and removes the flag file. The agent never creates it; protect the flag path with a deny rule or the protected-path gate.
- Close the window immediately after the approved action.
- In audit or CI runs, point the flag variable at a path that does not exist so the window can never open.

## Persisting environment from SessionStart

A `SessionStart` command hook can append `export NAME=value` lines to the file named by `$CLAUDE_ENV_FILE`; later Bash commands in the session see them.

## Testing checklist

```bash
S=<guardrail-setup>/scripts
python3 "$S/lint_hook_script.py" .claude/hooks/block-prod-db.py --event PreToolUse
python3 "$S/test_hook.py" run --cmd 'python3 .claude/hooks/block-prod-db.py' --sample PreToolUse:Bash --set command='npm test' --expect none
python3 "$S/test_hook.py" run --cmd 'python3 .claude/hooks/block-prod-db.py' --sample PreToolUse:Bash --set command='psql $PROD_URL' --expect deny
python3 "$S/test_hook.py" run --cmd 'python3 .claude/hooks/block-prod-db.py' --malformed
python3 "$S/validate_hooks.py" .claude/settings.json
```

Then trigger it once for real and watch for a `hook error` notice: a mistyped path in settings shows up there and nowhere else.
