# Checks and thresholds

All thresholds are review triggers, not verdicts. Quote the evidence; let the user decide.

## Token estimation

- Default: `bytes / 3.0` (`wc -c`). Claude-family tokenizers run roughly 2.6 to 3.5 bytes per token on markdown with paths and code spans. Print the divisor next to every figure.
- Prose-heavy text: words times 1.3 is an acceptable cross-check.
- A figure the harness reports (for example the `/context` breakdown) outranks every estimate and replaces the stack total; keep the estimates only for per-file ranking.
- Never convert tokens to currency without the user's bill.

## What loads when

| Item | Loaded | Counts as |
|---|---|---|
| Instruction files (`CLAUDE.md` chain, `AGENTS.md`) and their `@imports` | every turn | per-turn tax |
| Rules without a `paths:` scope | every turn | per-turn tax |
| Rules with a `paths:` scope | when matching files are touched | on demand |
| Auto-memory index | every turn (index only) | per-turn tax |
| Skill descriptions | listed every turn | per-turn tax (small each) |
| Skill bodies and `references/` | when the skill runs or the file is read | on demand |
| Agent descriptions | listed every turn | per-turn tax |
| Agent system prompt | on each spawn | per-spawn cost |
| MCP tool schemas | every turn unless the harness defers tools | per-turn tax, large |
| Hook output injected as context | each time the hook fires | per-fire cost |

## Checks

| # | Check | PASS | WARN | FAIL | Fix direction |
|---|---|---|---|---|---|
| 1 | Instruction file size | under 100 lines | 100 to 300 | over 300 | Move reference material to skills or docs; keep a thin pointer |
| 2 | Instruction chain total (global + project + imports) | up to 300 lines | over 300 | - | Deduplicate across levels |
| 3 | Memory index size | up to 500 lines | over 500 | over 1500 | Short index linking detail files; expire stale entries |
| 4 | Rule file size (unscoped) | up to 100 lines | over 100 | - | Trim or scope with `paths:` |
| 5 | Duplicate instructions (same rule in global and project rules, skill repeating the instruction file) | none | any | - | One canonical copy |
| 6 | Skill descriptions | listed total small | total over ~8,000 tokens, or a description over ~60 words | - | Shorten, disable unused skills, put rarely used ones behind a router |
| 7 | Agent descriptions and prompts | description up to 30 words, prompt up to 2,000 tokens | over either | - | One-sentence description; move detail to a reference file |
| 8 | MCP tools | few servers, schemas deferred or small | over 10 servers, or a server over 20 tools, or a server that wraps a free CLI | - | Remove, scope per project, or defer schemas with tool search |
| 9 | Tool count overall | up to 20 tools or ~10,000 schema tokens | over | - | Deferred tools plus tool search |
| 10 | Cache hygiene (see below) | none | per-turn volatile hook output | dynamic value inside the stable prefix | Remove, or move to the live tail |
| 11 | Model pins | none, or pinned with a reason | top tier pinned for routine work | - | Pin per task |
| 12 | Subagent fan-out | scoped briefs | over 5 parallel subagents with no aggregation | subagents told to re-read the whole repo | Short brief plus a few file paths per subagent |
| 13 | Long command output | redirected to a file | skill or command runs tests, builds or benchmarks with the output left in context | - | `cmd > run.log 2>&1`, then `grep` for the metric or `tail -n 50` on failure; never `tee` |
| 14 | Raw tool results in custom agent loops | file path plus a one-line receipt | raw result over ~2,000 tokens kept in history | - | Write to a file, keep path and receipt |
| 15 | Goal visibility in long custom loops | goal restated every 3 to 5 steps in the live tail | goal only in the opening message | - | Restate the goal in the tail |
| 16 | Output-to-input ratio (from dynamic evidence only) | 0.1 or higher | below 0.1 over many sessions | - | Too much context per answer: trim the loaded stack |
| 17 | Compaction habits | compacts at phase boundaries after writing the plan to a file | very long sessions never compacted, or compaction mid-task | - | Write the plan to a file, then compact between phases |

Combine 4 to 5 with the file's own purpose: a rule that must apply every turn is not bloat just because it is long, but it should say it once.

## Cache hygiene classes

The cache works on a stable prefix. Classify each dynamic value by where it lives:

| Where | Examples | Class |
|---|---|---|
| Stable prefix: system prompt, instruction files, unscoped rules, the tool list | a "today's date" line, a "current task" line, injected memory text, a tool list that changes mid-run | FAIL: every change is a cache miss |
| Per-turn hook output injected into the conversation | a hook that echoes the time, a random id, or `git status` on every prompt | WARN: adds tokens each turn and can move the prefix if it rewrites earlier content |
| Once-per-session hook (SessionStart) | branch name at start | PASS: runs once; fine unless the file it renders is regenerated every turn |
| Static literal | a fixed date inside a file nobody regenerates | PASS, note only |

Look for: `date`, `uuidgen`, `$RANDOM`, `mktemp`, `git status` in hook commands on per-turn events; `{{date}}`-style templates and "current time" lines in always-loaded files; a configured short cache lifetime.

## Dynamic validation (optional)

With the user's agreement, run the `session-token-usage-report` analyzer for the last week and read its digest. Cache hit share below 85 percent, or large uncached inputs clustering after a particular hook or file edit, supports a static finding. Without it, label cache findings "static evidence only".

## Optional external approach

Large tool outputs can be kept out of context by processing them in an isolated sandbox with a local index (an open-source MCP server does this). It installs packages at run time: pin a version, review it, and choose it deliberately; it is a recommendation to mention, never an action.
