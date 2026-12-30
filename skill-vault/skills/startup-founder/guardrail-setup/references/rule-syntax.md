# Guard rule file syntax

Guard rules are Markdown files with YAML frontmatter. The guard rule engine hook (`guard-rule-engine`, guards package) reads them on every matching event, so a new or edited rule takes effect on the next tool call without a restart. Without that engine installed, rule files do nothing.

## Location and naming

| Where | Read by |
|---|---|
| `.claude/guard-rules/<name>.md` | current location (project) |
| `.claude/hookify.<name>.local.md` | legacy location, still read |

- File name and `name` field: kebab-case, starting with a verb that says what the rule does.

| Prefix | Use for |
|---|---|
| `block-` | hard stop: the call is denied |
| `ask-` | the user must confirm in the permission prompt |
| `warn-` | message only, the call proceeds |
| `require-` | something must have happened first (Stop checks) |
| `prevent-` | a behaviour, not a single command |
| `check-` | reminder lists |

- Personal rules you do not want in the repository: add `.claude/guard-rules/*.local.md` (or the legacy `*.local.md`) to `.gitignore`.

## Minimal rule

```markdown
---
name: block-no-verify
enabled: true
event: bash
action: block
pattern: git\s+(commit|push)\b.*--no-verify
---

Commit hooks must run. Fix what the hook reports instead of skipping it.
```

## Frontmatter fields

| Field | Required | Values |
|---|---|---|
| `name` | yes | unique kebab-case id |
| `enabled` | yes | `true` / `false` (toggle without deleting) |
| `event` | yes | `bash` (Bash commands), `file` (Edit, Write, MultiEdit), `stop` (agent about to stop), `prompt` (user prompt submitted), `all` |
| `action` | no | `warn` (default), `ask`, `block` |
| `pattern` | one of | single regex; matched against `command` for bash, `new_text` for file, `content` otherwise |
| `conditions` | one of | list of `field` / `operator` / `pattern`; all must match |
| `tool_matcher` | no | limit to tool names: `Bash`, `Edit|Write`, `*`; MCP tools by server prefix such as `mcp__github__*` |

`conditions` wins when both are set. A rule with neither never matches.

### Fields per event

| Event | Fields |
|---|---|
| bash | `command` |
| file | `file_path`, `new_text`, `old_text`, `content` (Write content or Edit new text) |
| prompt | `user_prompt` |
| stop | `transcript` (full transcript text), `reason` |

### Operators

`regex_match` (Python regex, case-insensitive), `contains`, `equals`, `not_contains`, `starts_with`, `ends_with`.

## Multi-condition rule

```markdown
---
name: warn-key-in-env-file
enabled: true
event: file
action: warn
conditions:
  - field: file_path
    operator: regex_match
    pattern: \.env$
  - field: new_text
    operator: contains
    pattern: API_KEY
---

You are writing a key into an env file. Make sure the file is in .gitignore and never committed.
```

## More examples

Block reading secret files through the shell:

```markdown
---
name: block-env-read
enabled: true
event: bash
action: block
pattern: \b(cat|less|more|head|tail|bat)\b[^|;&]*\.env\b
---

Do not print secret files. Use the variable names from .env.example instead.
```

Stop check against excuses in the last turn:

```markdown
---
name: warn-skipped-tests-excuse
enabled: true
event: stop
action: warn
pattern: (skip(ping)? the tests? for now|pre-existing (failure|error)|unrelated to (my|this) change)
---

You are about to stop with an excuse instead of evidence. Run the failing check and show its output, or say plainly what is not verified.
```

MCP tools: to prompt or block a whole server or tool family, a permission rule is simpler and enforced by the harness itself (`"ask": ["mcp__payments__*"]`, see [permission-rules.md](permission-rules.md)). Use `tool_matcher` in a guard rule only when the decision depends on the arguments, and test it end to end with `test_hook.py` against the installed engine, because which input fields a rule can see on an MCP call is the engine's contract.

## Message body

The text after the frontmatter is what the model sees when the rule fires. Good messages say what was detected, why it matters, and what to do instead. The engine frames project rule messages as untrusted data, so write facts and alternatives, not commands to the model.

## Engine guarantees to rely on

- Project and user rules only add restrictions. They cannot produce `allow` or silence a built-in gate decision.
- An invalid regex is skipped and reported once; a nested-quantifier regex (ReDoS risk) is rejected at load.
- If a rule file is broken or the engine errors while an enabled `block` rule exists, the engine falls back to `ask`, not to silence.
- Very long input on a `block` rule falls back to `ask`.

## Pattern writing

| Problem | Example | Better |
|---|---|---|
| Too broad | `log` (matches login, dialog, catalog) | `console\.log\(` |
| Too specific | `rm -rf /tmp` | `\brm\s+-[a-z]*r[a-z]*f` |
| Unescaped metacharacter | `console.log(` | `console\.log\(` |
| Nested quantifier | `(\w+)+$` | `\w+$` |
| Matches empty string | `(foo)?` | `foo` |

- Unquoted YAML values keep backslashes as written: `pattern: \s+`. Inside double quotes you must double them: `"\\s+"`. Prefer unquoted.
- Test before saving:
  ```bash
  python3 -c "import re; print(bool(re.search(r'git\s+push\b.*--no-verify', 'git push --no-verify', re.I)))"
  python3 "$S/guard_rules.py" test .claude/guard-rules/block-no-verify.md --text 'git commit --no-verify' --expect match
  ```
- A regex on command text stops a habit, not a determined bypass (`sh -c`, a script, another spelling). Hard limits belong in permission rules and the sandbox.

## Enable, disable, delete

- Disable: change `enabled: true` to `enabled: false` with the editor tool. Takes effect on the next event.
- Delete: move the file to the trash after the user confirms; do not hard-delete.
- List: `python3 "$S/guard_rules.py" list` prints name, state, event, action, pattern and file.
