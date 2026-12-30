---
# am-template: claude-setup@1
paths:
  - "**/.claude/**"
  - "**/CLAUDE.md"
  - "**/.mcp.json"
---
# Claude Code setup
- Before saying something does not exist, check all three layers: project `.claude/`, project-local `*.local.*` and user `{{paths.claude_home}}/`. Artifacts: settings, agents, skills, hooks, commands, workflows, rules, output-styles, memory, MEMORY.md, CLAUDE.md, .mcp.json; plugin-provided ones through `/plugin` and `/hooks`. Load order and proof: z2o-os library method `context-file-architect`.
- Use only frontmatter fields and settings keys from the official documentation; check code.claude.com/docs when unsure. A misspelled output style field is ignored without an error, and a rule whose YAML does not parse loads without `paths`, that is, for every file.
- After a change, prove it: `python3 -m json.tool` for JSON, `bash -n` for scripts, `/hooks` for hooks, an `InstructionsLoaded` log entry for a rule.
- In a session that read external content, writing memory, rules, skills or settings needs approval (z2o-os taint gate). Trusted hosts live in `$MASTER_TAINT_DIR/config.json`; only the user clears the marker (`taint-clear`). MCP servers must be listed in the MCP registry (`$MASTER_MCP_REGISTRY`, default `~/.claude/mcp-registry.json`), otherwise every call asks.
- `{{?shared_context.dir}}` is shared with another tool: tell the user before changing anything there.
- Protected files in the shared directory never change: {{?shared_context.protected}}.
- Hooks, plugin installs, permission rules and scheduled tasks are persistent configuration (gate `{{approval_gates.G4_persistent_config}}`): get approval first.
- Record every third-party item (hook, plugin, MCP server, image) in `{{?queues.supply_chain_log}}`.
- MCP server or Desktop extension "Connection closed": read the server log first; the usual cause is dependency resolution (`uv`, `pip`). Procedure: z2o-os library method `mcp-troubleshooter`; without Desktop logs use `claude --debug` and `claude mcp get <name>`.
- MCP server logs: `{{?mcp.desktop_log_dir}}/mcp-server-<name>.log`.
- Isolated directories ({{#each isolated_dirs}}`{{.path}}`{{/each}}) keep their own strict configuration: nothing is copied from them into other workspaces or from other workspaces into them.
