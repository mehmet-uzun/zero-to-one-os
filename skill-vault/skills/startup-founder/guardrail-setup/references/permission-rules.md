# Permission rules

Permission rules are enforced by Claude Code itself, not by the model and not by a script that can crash or time out. Use them for every hard allow or deny. They live under `permissions` in a settings file:

```json
{
  "permissions": {
    "allow": ["Bash(npm run *)", "Bash(git commit *)"],
    "ask":   ["Bash(git push *)", "mcp__payments__*"],
    "deny":  ["Read(./.env)", "Read(./secrets/**)", "Edit(/infra/prod/**)"]
  }
}
```

## Precedence

- Evaluated in order deny, then ask, then allow; the first match wins and specificity does not change the order. An allow rule cannot carve an exception out of a deny rule.
- A deny at any settings level (user, project, local, managed) beats an allow at any other level.
- A hook's `allow` never overrides a deny or ask rule. A hook's exit 2 blocks even when an allow rule matches.
- `deny` and `ask` rules in a project apply immediately; project `allow` rules apply only after the folder's workspace trust is accepted.
- A bare tool name in `deny` (`"WebFetch"`, `"Bash"`) removes the tool from the model's context entirely.

## Syntax

`Tool` or `Tool(specifier)`.

| Rule | Matches |
|---|---|
| `Bash` / `Bash(*)` | every Bash command |
| `Bash(npm run build)` | exactly that command |
| `Bash(npm run *)` | `npm run`, `npm run build`, `npm run test --watch` (space before `*` matters: `Bash(ls *)` does not match `lsof`) |
| `Bash(git log *)` | only `git log ...`; put the `*` after the subcommand |
| `Read(./.env)` | that file, relative to the current directory |
| `Edit(/src/**/*.ts)` | relative to the settings file's project root (single leading slash) |
| `Read(//etc/hosts)` | absolute path (double slash) |
| `Read(~/.ssh/**)` | under the home directory |
| `WebFetch(domain:example.com)` | fetches to that domain |
| `mcp__github` or `mcp__github__*` | every tool of the `github` MCP server |
| `mcp__github__get_*` | that server's `get_` tools |
| `Agent(Explore)` | that subagent |
| `Agent(model:opus)` (deny/ask only) | calls with that parameter value |

Read and Edit paths use gitignore syntax. `Edit` rules cover every built-in editing tool; a `Read` deny also blocks Edit and Write on that path.

## Mistakes that silently do nothing

| Written | Problem | Write instead |
|---|---|---|
| `Write(docs/**)`, `MultiEdit(...)`, `NotebookEdit(...)` | path rules on these tools are never consulted | `Edit(docs/**)` |
| `Glob(src/**)` | same | `Read(src/**)` |
| `mcp__mail__send(to:x)` | MCP rules with parentheses are skipped at load | `mcp__mail__send` |
| `Bash(command:rm *)` | primary content field cannot be matched by parameter | `Bash(rm *)` |
| allow `Bash(git * main)` | `*` before the subcommand allows `git push origin main`, `git -c ... diff main` | one rule per subcommand |
| allow `*` or `mcp__*` | unanchored allow globs are skipped | `mcp__<server>__*` |
| `Read(/etc/app/secret.conf)` | single slash anchors at the settings source, not `/` | `Read(//etc/app/secret.conf)` |

`validate_hooks.py` reports all of these.

## What a Bash rule does not stop

A Bash rule matches the command text after compound commands are split (`&&`, `||`, `;`, `|`, `&`, newlines; subshells and `$()` included for deny/ask) and wrappers are stripped (`timeout`, `time`, `nice`, `nohup`, `stdbuf`, bare `xargs`). It does not stop the same program spelled differently:

| Rule | Stops | Does not stop |
|---|---|---|
| `Bash(rm *)` | `rm -rf build/` | `/bin/rm -rf build/`, `bash -c 'rm -rf build/'`, a Python script that deletes |
| `Bash(curl *)` | `curl https://x` | `/usr/bin/curl https://x`, `sh -c 'curl ...'` |
| `Bash(git push *)` | `git push origin main` | `git -C . push`, `git -c x=y push` |

So a deny rule on command text is a guard against habits. For file and network limits that hold whatever the command text says, enable the sandbox (`sandbox-configuration`). Read and Edit deny rules also do not cover a script that opens files itself.

## Patterns worth copying

**Draft-only messaging surface.** Let the agent draft but not send: allow the draft tools, deny the send tools, and let the user send from their own client.

```json
{"permissions": {"deny": ["mcp__mail__send_message", "mcp__mail__send_draft", "mcp__chat__post_message"],
                 "allow": ["mcp__mail__create_draft", "mcp__mail__search"]}}
```

Check every entry point: if the same capability exists in a second MCP server or a CLI, close it there too.

**Freeze a path.** `"deny": ["Edit(/src/legacy/**)"]` in `.claude/settings.local.json` (not committed). Unfreeze by removing the rule. Bash writes to that path are not covered; add the sandbox write allowlist or the protected-path gate when that matters.

**Secrets out of reach.**

```json
{"permissions": {"deny": ["Read(./.env)", "Read(./.env.*)", "Read(./secrets/**)", "Read(~/.ssh/**)", "Read(~/.aws/**)"]}}
```

Keep `.env.example` readable; it is the documentation of the variable names.

**Unattended and scheduled runs.** Give each scheduled task its own narrow tool list (`--allowedTools`, or a task-specific settings file) instead of reusing the interactive allowlist. Remove send, publish and delete tools from that list entirely; an unattended run that needs approval writes an approval card and stops.

**Long or risky autonomous work.** Run it in a git worktree or a container with a write allowlist, and merge the result only after reviewing the diff.

**Your own MCP server or script tool.** Default to read-only: do not expose write tools unless an enable flag is set; make every write take `confirmed: false` first and return a preview (with the count and sample ids when over 20 items); check in this order: enabled, schema, rate limit, confirmation, execute. Then mark the write tools `ask` in permissions.

## Applying a change

1. Write the fragment (`{"permissions": {...}}`) to a temp file.
2. `python3 "$S/merge_settings.py" --settings <settings file> --fragment frag.json --diff > "$TMPDIR/proposed.json"` and show the diff.
3. After the user agrees, write the proposed content to the settings file with the editor tool.
4. `python3 "$S/validate_hooks.py" <settings file>`, then confirm with `/permissions` that the rule appears with the expected source file.
