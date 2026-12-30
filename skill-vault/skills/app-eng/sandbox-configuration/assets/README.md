# Baseline templates

Two starting points for a new user's `~/.claude/settings.json`. They hold no personal value (no names, paths of a
person, hosts or accounts), only generic deny and ask patterns and safe defaults. Merge them, never copy them over
an existing file.

| File | What it sets |
|---|---|
| `settings.baseline.json` | sandbox on with no unsandboxed retry, telemetry and error reporting off, subprocess environment scrub (variables named KEY, SECRET, TOKEN, PASS or CREDENTIAL do not reach tools), transcript cleanup after 90 days, skill listing budget, small workflows, an empty `deniedMcpServers` list to fill in (see the notes) |
| `permissions.baseline.json` | bypass mode disabled; `Read` deny for credential stores, `.env` files (examples free) and key files; `Bash` deny for force push, hard reset, `git clean -f`, `chmod 777` and `sudo`; `ask` for push, release, publish, remote copy, container data deletion, HTTP writes, MCP send, share, calendar, vacation, filter and move-to-cloud tools, and edits of Claude settings, rules, hooks, `CLAUDE.md` and `.mcp.json` |

Notes:
- `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` also turns off auto-allow for sandboxed Bash; leave it out if you rely on
  `autoAllowBashIfSandboxed`.
- Nothing here sets `permissions.defaultMode`, `disableAllHooks` or `sandbox.enabled: false`, so
  config-change-guard (z2o-guards) never blocks a merged result.
- The deny patterns overlap the core gates on purpose: a permission rule holds when a hook times out or is
  switched off.
- `deniedMcpServers` stays empty in the template. Add a plugin's bundled MCP server there when a connected
  connector or desktop extension already serves the same service, or when the server is unused:
  `{"serverName": "plugin:<plugin>:<server>"}`. The plugin keeps its skills; only the server is blocked. Do not
  disable the whole plugin for this. The list is merged across every settings scope, so an entry anywhere blocks
  the server; run `/reload-plugins` or open a new session afterwards.

Merge with the dry run of the skill's script, read every line of the diff, then apply only after the person
approved it (persistent configuration):

```bash
python3 "<skill-dir>/scripts/merge_settings.py" --profile "<skill-dir>/assets/permissions.baseline.json" \
    --target ~/.claude/settings.json --scope user
python3 "<skill-dir>/scripts/merge_settings.py" --profile "<skill-dir>/assets/settings.baseline.json" \
    --target ~/.claude/settings.json --scope user
```

Arrays only gain the missing entries. A scalar takes the template's value (a move away from a strict value is
refused), so the person's own choices are kept by merging a copy: copy the template to `$TMPDIR`, drop every key
the target already sets (for example `workflowSizeGuideline` or `cleanupPeriodDays`), then merge the copy. Roll
back with the command the script prints after `--apply`.
