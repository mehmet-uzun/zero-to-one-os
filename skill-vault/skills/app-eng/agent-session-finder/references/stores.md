# Session stores and subagent linkage

## Parsed by the script

| Platform | Location | Notes |
|---|---|---|
| `claude` | `~/.claude/projects/<encoded-cwd>/<session-id>.jsonl`; `~/.claude/transcripts/*.jsonl` | file name = session id; lines carry `sessionId`, `cwd`, `gitBranch`, `message.model`, `timestamp` |
| `claude` subagents | `projects/<proj>/<session-id>/subagents/agent-<agentId>.jsonl` (+ `.meta.json` with `agentType`, `description`) and `.../subagents/workflows/wf_<id>/agent-*.jsonl` | directory name = parent session id; lines carry `isSidechain: true` |
| `codex` | `$CODEX_HOME` or `~/.codex`: `sessions/**/rollout-*.jsonl`, `archived_sessions/rollout-*.jsonl` | first line `session_meta` with `id`, `cwd`; spawned threads carry `source.subagent.thread_spawn.parent_thread_id`, `agent_nickname`, `agent_role` |
| `generic` | any directory passed with `--root` | JSONL whose lines hold `message.role` or `payload.role` plus text |

Codex also keeps thread metadata in `state_*.sqlite` (tables `threads`, `thread_spawn_edges`); the script does not open it, the rollout files carry the same linkage.

## Other products (not parsed; point a read-only search at them)

| Product | Usual location (Unix/macOS) |
|---|---|
| OpenCode | `~/.local/share/opencode` or `~/.opencode` (SQLite `opencode.db`, `session.parent_id` links children) |
| Gemini CLI | `~/.gemini/tmp/*/chats` |
| Qwen | `~/.qwen/projects/*/chats` |
| Kimi | `~/.kimi/sessions/*/*/wire.jsonl` |
| Factory Droid | `~/.factory/sessions/*/*.jsonl` |
| Amp | `~/.local/share/amp/threads/T-*.json` |
| Cursor CLI | `~/.cursor/chats/*/*/store.db` |
| Aider | `.aider.chat.history.md` in each project root |
| Roo, Kilo, Cline | VS Code `globalStorage/<extension>/tasks/*` |

For these, use `--root <dir> --platform generic` when the files are JSONL, otherwise `rg -il "<query>" <dir>` on text stores and a read-only `sqlite3 -readonly <db> ".tables"` to inspect a database before querying it. Usage-only sources (telemetry, token caches, usage CSV) hold no prompts and cannot answer "what did we do".

## Subagent linkage cheat sheet

| Platform | Child identity | Parent linkage |
|---|---|---|
| Claude | `agent-<agentId>.jsonl` | directory `<session-id>` above `subagents/` |
| Codex | own rollout file | `thread_spawn.parent_thread_id` in `session_meta` |
| OpenCode | session row | `parent_id` column |

## Manual fallback

```bash
# recent Claude sessions whose prompts mention a phrase (file names are session ids)
rg -l -i "login timeout" ~/.claude/projects/*/*.jsonl | head
# subagent transcripts only
rg -l -i "login timeout" ~/.claude/projects/*/*/subagents
```
Open the matching file and read the surrounding lines; the first line of a subagent file is its delegated task prompt.
