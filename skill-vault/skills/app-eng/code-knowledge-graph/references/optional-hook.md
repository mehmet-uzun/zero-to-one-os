# Optional hook: graph hints before broad searches

`scripts/kg_hook_augment.py` is a fail-open, context-only hook:

- **PreToolUse on Grep or Glob:** if the search pattern contains a symbol name (4 to 96 characters, common keywords skipped) that matches graph nodes, it adds up to 5 matching node ids as `additionalContext` with the command to fetch their 1-hop neighbourhood.
- **SubagentStart:** tells every subagent that a graph exists and how to query it, so delegated work does not start with a repo-wide grep.

It never denies, asks or rewrites a tool call. Errors, a missing graph, a graph over 20 MB, a short pattern or an in-process deadline of 0.8 s all end with exit 0 and no output. It reads only the graph file and makes no network calls.

## Wire it up

Add the entries by hand to the settings file where you want them (user or project scope), using the absolute path of this skill's `scripts/` directory. Keep any existing hooks; add these alongside them.

```json
{
  "hooks": {
    "PreToolUse": [
      {"matcher": "Grep|Glob", "hooks": [{"type": "command", "command": "python3 \"<skill-dir>/scripts/kg_hook_augment.py\"", "timeout": 2}]}
    ],
    "SubagentStart": [
      {"hooks": [{"type": "command", "command": "python3 \"<skill-dir>/scripts/kg_hook_augment.py\"", "timeout": 2}]}
    ]
  }
}
```

If you script the installation, write and remove only these entries (identify them by the script path), never the user's other hooks.

## Test before enabling

From a directory that contains a graph (or a parent of one):

```bash
# matching search: prints a hookSpecificOutput JSON with additionalContext
printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Grep","cwd":"'"$PWD"'","tool_input":{"pattern":"<a symbol from the graph>"}}' \
  | python3 "<skill-dir>/scripts/kg_hook_augment.py"; echo "exit=$?"

# non-matching search: prints nothing, exit 0
printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Grep","cwd":"'"$PWD"'","tool_input":{"pattern":"zzqqxx"}}' \
  | python3 "<skill-dir>/scripts/kg_hook_augment.py"; echo "exit=$?"
```

Both runs must exit 0. If a matching search prints nothing, check that the graph sits at `.ua/knowledge-graph.json`, `.understand-anything/knowledge-graph.json` or `graphify-out/graph.json` within 8 parent directories of `cwd`.

## Remove

Delete the two entries from the settings file. The hook keeps no state.
