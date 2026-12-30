# Cleanup mode (optional, main session only)

Collecting stale configuration needs a human decision per item. Run this only when the user asks to clean up, never inside the audit subagent, and never autonomously.

## Principles

1. One candidate, one decision: show the evidence, ask `[y/n/skip]`, wait. No "yes to all".
2. Soft delete first: rename to `.disabled` or move into a dated trash folder under the same configuration directory (`_gc_trash/<date>/`). Hard delete only when the user explicitly asks.
3. Log every action with its undo instruction to `gc_log.md` in the configuration directory.
4. About 20 candidates per run. Age is a signal, not a verdict: a skill unused for 60 days may be seasonal.
5. Only the user's agent configuration directories and the project's own `.claude/`. Never source trees, never other projects.
6. Memory entries are not handled here: merging or expiring memory needs reading both entries and keeping the newer truth; hand that to a memory-curation method.

## Channels and staleness signals

| Channel | Where | Signals |
|---|---|---|
| Skills | skills directory | overlapping names; never triggered in recent transcripts; empty or broken `SKILL.md`; domain mismatch with the user's work |
| Hooks | hooks directory plus settings | script on disk referenced by no hook entry; superseded old version |
| Permissions | `permissions.allow` in settings | duplicates; specific entries already covered by a wildcard; one-off grants from past experiments |
| MCP servers | project `.mcp.json` and user config | fails to connect; functional duplicate; long unused |
| Scheduled jobs | wherever the user keeps them | fired one-shots older than 30 days; jobs whose script is gone |
| Project history | per-project session folders | stale handoff snapshots superseded by newer state |
| Caches | cache, file-history, logs, shell-snapshots | large and older than 30 days |

## Procedure

1. Scan the chosen channels (all if none named). Collect: path, channel, signal, size, last modified.
2. Rank by confidence (broken or orphaned first, merely old last). Present a numbered table of at most 20.
3. For each candidate, show the evidence and ask. Stop whenever the user says so.
4. Apply confirmed items with the soft-delete move or rename:

```bash
gc_date=$(date +%Y-%m-%d)
mkdir -p "<config-dir>/_gc_trash/$gc_date"
mv "<config-dir>/skills/<name>" "<config-dir>/_gc_trash/$gc_date/"
echo "$(date -Iseconds) moved skills/<name> -> _gc_trash/$gc_date/ (undo: move it back)" >> "<config-dir>/gc_log.md"
```

5. Permission entries live in JSON, which has no comments: back up the settings file first, record each removed entry verbatim in `gc_log.md`, then remove it with `jq`.
6. Report reclaimed size, channels still healthy, and a suggested next review date. Re-run the inventory to show the new always-loaded total.

Orphaned hook script check:

```bash
for f in <config-dir>/hooks/*; do
  name=$(basename "$f")
  grep -rq "$name" <config-dir>/settings.json 2>/dev/null || echo "ORPHAN: $f"
done
```

Duplicate permission entries: `jq -r '.permissions.allow[]' <settings-file> | sort | uniq -d`.

## Anti-patterns

- Bulk approval ("delete all 15?").
- Deleting without a trash copy or `.disabled` rename.
- Treating "old" as "dead".
- Editing files the user did not name or that live outside the configuration directories.
