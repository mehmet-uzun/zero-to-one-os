# Three-bucket classification and tool translation

Show this table to the user before writing anything.

| Bucket | What goes in | Action |
|---|---|---|
| Keep verbatim | Formats, schemas, regexes, flags, thresholds, question banks, checklists, decision tables: the value the source brings | Copy as is |
| Adapt | Tool names, paths, naming, voice, opinions, example data, cadence, environment assumptions | Rewrite; record `old -> new` and why |
| Add | Cross-references to local components, composition notes ("feeds X", "hands off to Y"), local conventions | New sections |

Report format:

```
## Classification: <source skill>
### Keep verbatim
- <piece>
### Adapt
- <source piece> -> <new piece> (why)
### Add
- <new piece> (composes with <component>)
Proceed? yes / edit / no
```

## Tool name translation (Claude Code names on the right)

| Source says | Use |
|---|---|
| read_file, view, cat | Read |
| write_file, create_file | Write |
| edit_file, str_replace, apply_patch | Edit |
| run_shell, terminal, execute_command | Bash |
| grep, search_files, ripgrep | Grep |
| find_files, list_dir, glob | Glob |
| web_search, browse, fetch_url | WebSearch, WebFetch |
| spawn_agent, delegate, sub-agent | Agent |
| todo, task_list | TodoWrite |

Report every translated name in `.source.json` under `translated`. If the source relies on a tool the host lacks, note it as a missing capability instead of inventing a substitute. A name part that the platform reserves (for example a vendor word in the skill name) gets a prefixed name; report the rename.

## Platform checks
- Frontmatter fields not in the host's skill spec: drop or move under `metadata`.
- Slash-command syntax of another harness: rewrite as a plain trigger sentence.
- Paths such as another tool's config directory: replace with a placeholder or a repo-relative path.
