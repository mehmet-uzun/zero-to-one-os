# guard-rule-engine

Runs Markdown guard rules on Bash/PowerShell, file edit, MCP, prompt and stop events. Rules take effect on the next event, no restart. The engine only runs rules; writing them is the job of the guard setup skill or the user.

## Where rules live

| Scope | Path | Trust |
|---|---|---|
| User | `${CLAUDE_CONFIG_DIR:-~/.claude}/guard-rules/*.md` | trusted |
| Project | `<project>/.claude/guard-rules/*.md` | untrusted (repository content) |
| Legacy | `<project>/.claude/hookify.*.local.md` | untrusted, read unchanged |

Keep personal rules in the user folder. Commit shared project rules; add `.claude/guard-rules/*.local.md` to `.gitignore` for private project rules.

## Rule format

```markdown
---
name: block-env-read          # verb first: warn-, block-, ask-, require-, prevent-
enabled: true
event: bash                   # bash | file | mcp | stop | prompt | all
when: pre                     # tool events only: pre (default) or post (sees the tool output)
action: block                 # warn (default) | ask | block; there is no allow
tool_matcher: Bash            # optional globs, | separated: mcp__*__delete*|Edit
conditions:                   # all must match; or use `pattern:` for one regex on the default field
  - field: command
    operator: regex_match     # regex_match | contains | equals | not_contains | starts_with | ends_with
    pattern: (cat|less|head|tail)\s+\.env\b
---
Message shown when the rule fires: what was detected, why it matters, what to do instead.
```

Default field for `pattern:`: bash `command`, file `new_text`, mcp `tool_input`, prompt `user_prompt`, stop `last_assistant_message`.

Fields: `command`, `file_path`, `new_text` (Write content, Edit new_string, MultiEdit joined, NotebookEdit new_source), `old_text`, `content`, `tool_name`, `tool_input` (JSON text), any `tool_input` key, `output` (post only), `user_prompt`, `last_assistant_message`, `transcript` (last 50,000 characters of the transcript file), `cwd`, `permission_mode`, `agent_type`.

Regex: Python syntax, case-insensitive. Unquoted YAML values are literal (`\s` stays `\s`); in double quotes write `\\s`. A group that repeats a quantified group, such as `(a+)+`, is refused because it can stall matching.

## What each action does

| Event | warn | ask | block |
|---|---|---|---|
| PreToolUse | context to Claude and a user notice | permission prompt | tool call denied, reason to Claude |
| PostToolUse | context to Claude | feedback next to the result | feedback next to the result |
| UserPromptSubmit | context to Claude | Claude is told to confirm with the user | prompt rejected |
| Stop | user notice only | user notice only | Claude continues once (not again while `stop_hook_active`) |

## Trust and failure behaviour

- Rules only add caution. A deny or ask from any hook outranks an allow, so no rule can loosen another guard.
- Project rules: block and ask take effect; the message reaches Claude inside an "untrusted project rule" frame, cut to 600 characters. A project warn is shown to the user only unless the user config sets `"trust_project_rules": true`. Trust is read only from `~/.claude/guard-rules/config.json`, never from environment variables (a repository can set those in its settings file).
- Invalid rule: skipped and reported once per session.
- Fail-closed for block rules: an unreadable rule file that declares `action: block`, or an engine error while a block rule is active, turns PreToolUse into ask. Input longer than `max_match_chars` (20,000) is regex-checked on its head only; when a block rule then finds nothing, PreToolUse asks.
- Block and ask decisions are appended to the tamper-evident audit log when it is installed.

User config, optional (`~/.claude/guard-rules/config.json`):

```json
{"trust_project_rules": false, "max_match_chars": 20000, "transcript_tail_chars": 50000}
```

## Examples

`examples/` holds ready rules; copy the ones you want into a rule folder:

| File | Event | Action | Source idea |
|---|---|---|---|
| `block-env-read.md` | bash | block | reading `.env` with cat, less, head, tail, editors |
| `warn-console-log.md` | file | warn | console.log added to JS/TS |
| `warn-sensitive-file-edit.md` | file | warn | editing .env, credentials or secrets files |
| `require-tests-before-stop.md` | stop | block (disabled) | no test command in the transcript tail |
| `warn-rationalization-stop.md` | stop | warn | "pre-existing bug", "skipping tests for now" wording |
| `ask-mcp-destructive.md` | mcp | ask | delete, remove, drop, purge MCP tools |
| `warn-prod-deploy-prompt.md` | prompt | warn | production deploy checklist |

## Check and test

```bash
python3 plugins/guards/scripts/guard-rule-engine.py --lint                 # list rules, exit 1 on invalid
python3 plugins/guards/scripts/guard-rule-engine.py --self-test            # 34 built-in cases
python3 -c "import re; print(re.search(r'your_pattern', 'sample text', re.I))"
echo '{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"ls"},"cwd":"."}' \
  | python3 plugins/guards/scripts/guard-rule-engine.py                    # empty output = no rule fired
```

Disable: `MASTER_GUARD_RULES_OFF=1`.
