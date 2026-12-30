# z2o-os templates

Rule and instruction templates that `scripts/render_rules.py` fills with the zero-to-one-os profile
(`~/.config/zero-to-one-os/profile.json`, schema in `docs/reference/profile.schema.json`). Nothing here is loaded into
context by the plugin: a plugin cannot ship `.claude/rules`, and the SessionStart rule budget is spent. The setup
command renders the templates, shows the result and the diff, and copies a file only after explicit approval
(persistent configuration, gate `approval_gates.G4_persistent_config`).

| Template | Kind | Installed as | Loads |
|---|---|---|---|
| `rules/frontend.md` | rule | `~/.claude/rules/am-frontend.md` | when a css, scss, html, js, ts, tsx or jsx file is read |
| `rules/shell-scripting.md` | rule | `~/.claude/rules/am-shell-scripting.md` | `*.sh`, `hooks/**` |
| `rules/wordpress.md` | rule | `~/.claude/rules/am-wordpress.md` | `*.php`, `wp-content/**`; points to the `wordpress-hardening` method |
| `rules/selfhost.md` | rule | `~/.claude/rules/am-selfhost.md` | `selfhost.dir`, compose files; points to the `local-selfhost-stack` method |
| `rules/claude-setup.md` | rule | `~/.claude/rules/am-claude-setup.md` | `.claude/**`, `CLAUDE.md`, `.mcp.json` |
| `rules/task-map.md` | rule, no `paths` | `~/.claude/rules/am-task-map.md` | every session; only when `task_map.rows` is filled |
| `claude-md/working-style.md` | marked block | inside `~/.claude/CLAUDE.md` | every session |

Template text is English; the reply language comes from the profile (`locale.lang`), not from these files.

## Commands

```
python3 plugins/z2o-os/scripts/render_rules.py                      # rendered text and targets, writes nothing
python3 plugins/z2o-os/scripts/render_rules.py --json --only selfhost
python3 plugins/z2o-os/scripts/render_rules.py --out "$TMPDIR/am-rules"   # DIR/am-<name>.md; --force to overwrite
python3 plugins/z2o-os/scripts/render_rules.py --check ~/.claude/rules ~/.claude/CLAUDE.md
python3 plugins/z2o-os/scripts/render_rules.py --suggest-task-map
```

Exit codes: 0 ok, 1 drift (`--check`), 2 template or profile error, 5 needs-input (every selected template),
6 a file exists in `--out` (no `--force`). `--json` output lists `overlaps`: rule files already in
`~/.claude/rules` (not `am-*`) that share a `paths` glob with the rendered rule. Copying next to an overlapping file
loads both when a matching file is read; setup shows the diff instead and retires the old file only through its own
approval card.

## Syntax

- `{{a.b}}`: required profile value (dotted key, `a[0].b` for lists). Empty or unknown key: render error, exit 2.
  Templates use it only for keys whose schema default is never empty (gates, `paths.claude_home`).
- `{{?a.b}}`: optional. When the value is null, `""`, `[]` or `{}`, the whole line drops.
- `{{?a.b=value}}`: the line stays only when the value equals `value`; renders as nothing.
- `{{#each list}}...{{/each}}` on one line: the segment repeats per item, joined with `, `; when the line is only the
  block, each item becomes its own line. `where field` keeps items whose field is set, `where !field` the others. Inside
  the block `{{.field}}` reads the item; an empty item value drops that item. No item left: the line drops.
- Filters: `|dirglob` (`~/lab/stack` → `**/lab/stack/**`), `|arrow` (list joined with ` → `), `|gate` (`; gate: X` or
  nothing).
- Computed values: `_delete` (`delete.command`, else the `trash`, `gio trash`, `trash-put` fallback), `_date_cmd`
  (`date` command for `locale.date_format`), `_vm_delete` (container VM delete command for `selfhost.runtime`).
- Values under the home directory render as `~/...`. Lists render comma separated, maps as `KEY=value`.
- Marker: the first lines carry `am-template: <name>@<version>` (rules: a YAML comment inside the frontmatter, which
  keeps `---` as the first line; blocks: the begin comment). Render adds `sha256=<template sha256>`; `--check` reports
  `stale` when the template changed since the copy was made and `modified` when the copy differs from a fresh render.
  `needs=<key>` in a template marker makes the template return needs-input while that key is empty.
- Platform: lines name both macOS and Linux forms; there is no render-time platform branch, so the output is the same
  on every machine.

Rendered rules stay under 2,400 characters with a few services; the task map without rows is under 1,500.

## Filling the task map

`task_map.rows[]` items are `{"domain": "...", "chain": ["tool", "tool"], "gate": "G2_deploy" | null}`;
`task_map.areas` is one free-text line naming the user's work areas. No default rows exist: a default map full of
one source's tools would be a hidden priority. `render_rules.py --suggest-task-map` lists the installed tools of every
area in alphabetical order (repo, local overlay and native skills mixed, no source order); the user picks the rows.

- 5 to 12 areas, at most 4 tools per area, one line per area, at most 220 characters per line.
- Only installed tool names (from `/plugin` and the skill list, or the suggestion output).
- Gate names are `approval_gates` keys (`G1_publish`, `G2_deploy`, `G4_persistent_config`).
- Substantial multi-step areas name a workflow; a focused side question names a subagent.

Example (format only): `{"domain": "Bug", "chain": ["z2o-os:debug-root-cause", "z2o-os:test-driven-development"], "gate": null}`
renders as `- **Bug**: z2o-os:debug-root-cause → z2o-os:test-driven-development`.

## Working style block

`claude-md/working-style.md` renders a block between `<!-- zero-to-one-os:working-style begin ... -->` and
`<!-- zero-to-one-os:working-style end -->`. Setup replaces only that block in `~/.claude/CLAUDE.md` and never touches
text outside it. Profile keys: `working_style.plan_approval` (`architecture` or `always`), `working_style.orchestration`
(`workflow-first` or `inline`), `delete.command`; an unset key drops its line.
