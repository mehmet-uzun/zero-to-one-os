# Workspace skeleton

Template tree for `ritual.py scaffold` (z2o-commands). Nothing here is copied as is:

- `*.md` files are templates. `{{name}}` is a label from `scripts/rituals/labels.json` in the profile language (`locale.lang`, English fallback); `{{name.0}}` picks one item of a list label, and a list label without an index becomes one line per item.
- `.gitkeep` marks a directory to create; the marker itself is not copied.
- `README.md` (this file) is not part of the skeleton.
- The workspace instruction file (`<root>/CLAUDE.md`) comes from `../templates/project-claude-md.template.md`, with `{{map_rows}}`, `{{ritual_rows}}` and `{{rules_rows}}` built from the resolved paths. It is kept outside this tree on purpose: a file with that name inside the plugin would be loaded as instructions by a session opened here.

Each path maps to a profile key (table `LAYOUT` in `scripts/rituals/ritual.py`). When the profile already sets that key, the file or directory goes to the profile's path instead of `<root>/<path>`. The scaffold never overwrites an existing file and never writes the profile itself: it prints the keys setup should add (`profile_patch`).

| Path | Profile key |
|---|---|
| `tasks/todo.md` | `queues.todo` |
| `tasks/lessons.md` | `queues.lessons` |
| `tasks/SCHEMA.md` | `queues.lesson_schema` |
| `tasks/lessons-candidates/` | `queues.lesson_candidates` |
| `reports/` | `paths.reports_dir` |
| `notes/daily/` | `sources.daily_notes` |
| `notes/taskboard.md` | `sources.taskboard` |
| `notes/scratchpad.md` | `sources.scratchpad` (proposed key; without it the scratchpad is found next to the task board) |
| `outbox/pending/`, `outbox/approved/`, `outbox/published/` | `queues.outbox.pending`, `.approved`, `.published` |
| `handoffs/` | `paths.handoffs_dir` (proposed key) |
| `briefs/` | `rituals.outputs.brief` (proposed key) |
| `proposals/` | `sources.proposals` |
| `CLAUDE.md` (from the template folder) | none: always `<root>/CLAUDE.md` |
