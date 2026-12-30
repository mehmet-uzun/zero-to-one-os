# insecure-code-sensor

Flags known insecure code patterns right after Claude edits a file, so they are fixed before the change ships. An optional second layer reviews each commit and push in the background with a headless CLI run and wakes Claude when it finds something.

## Layer 1: pattern sensor (on by default)

Runs on PostToolUse for Edit, Write, MultiEdit and NotebookEdit. Local, deterministic, no network.

| Rule | Scope | Catches |
|---|---|---|
| github_actions_workflow | `.github/workflows/*.yml` | untrusted `${{ github.event.* }}` / `github.head_ref` in a workflow |
| child_process_exec, new_function_injection | JS/TS | shell-string exec, `new Function` |
| eval_injection | all but prose/json/yaml | `eval(` (not `model.eval()`) |
| react_dangerously_set_html, document_write_xss, innerHTML_xss, outerHTML_xss, insertAdjacentHTML_xss | JS/TS | DOM XSS sinks |
| pickle_deserialization, os_system_injection | Python | `pickle.load(s)`, `os.system` |
| python_subprocess_shell | code | `subprocess.*(..., shell=True)` |
| go_exec_shell_injection | any | `exec.Command("sh", ...)` |
| unsafe_yaml_load, yaml_unsafe_load_variants | any | `yaml.load` without SafeLoader, `yaml.unsafe_load` |
| node_createcipher_no_iv, aes_ecb_mode | any | `crypto.createCipher`, ECB mode |
| tls_verification_disabled | any | `verify=False`, `rejectUnauthorized: false`, `InsecureSkipVerify: true`, `NODE_TLS_REJECT_UNAUTHORIZED=0` |
| marshal_loads, shelve_open, pickle_variants_load, pickle_wrapper_load, torch_unsafe_load | any | pickle-equivalent loaders |
| xml_unsafe_parse | any | stdlib XML parsers (XXE) |
| script_src_without_sri | any | external `<script src>` without `integrity` |
| sql_string_interpolation | code | SQL in f-strings, `.format`, `%`, `+` or JS template literals |

Behaviour:
- Prose files (`.md`, `.mdx`, `.txt`, `.rst`, `.adoc`) are silent.
- A line with `security-ok: <reason>`, `nosec` or `SAFETY:` (or the line right below such a comment) is a documented exception.
- Pre-existing code is not re-flagged: the pattern must not be in Edit's `old_string`, nor in the file at git HEAD for Write.
- Each file and rule is reported once per session as context for Claude, plus a one-line user notice.
- Strict profile (`MASTER_CODE_SENSOR_PROFILE=strict`, or guard mode strict: `MASTER_GUARD_PROFILE=strict` or `/z2o-commands:toggle guard strict`, read through `_am_mode.py`): the same check runs at PreToolUse and denies the first attempt per file and rule in a session; a retry after a fix or a justification passes.

Extra rules, additive only: `security-patterns.json` in `~/.claude/`, `<project>/.claude/` or `<project>/.claude/security-patterns.local.json`. See `security-patterns.example.json`. At most 50 rules, reminders cut to 1 KB, ReDoS-shaped regexes skipped, project reminders marked as repository text. Built-in rules cannot be switched off one by one.

## Layer 2: background review (off by default)

`MASTER_CODE_SENSOR_REVIEW=1` enables it. After `git commit`, `git push` and Graphite `gt create|modify|submit`, a PostToolUse hook with `if` filters and `asyncRewake` runs the session's own CLI headlessly:

```
claude -p --settings '{"disableAllHooks": true}' --allowedTools Read,Grep,Glob \
  --disallowedTools Bash,Edit,Write,NotebookEdit,WebFetch,WebSearch,Agent --output-format text
```

No SDK or package is installed at session start. The prompt is `review-prompt.md` (method, 25+ vulnerability classes, exclusions, JSON output). Findings at or above `MASTER_CODE_SENSOR_MIN_SEVERITY` (default `high`) wake Claude through exit code 2; the same file and category is not repeated within an hour.

| Limit | Default | Variable |
|---|---|---|
| Reviews per hour / per session | 20 / 40 | `MASTER_CODE_SENSOR_REVIEWS_PER_HOUR`, `_REVIEWS_PER_SESSION` |
| Files per review (riskiest paths first) | 30 | `MASTER_CODE_SENSOR_MAX_FILES` |
| Commits per push range | 50 | `MASTER_CODE_SENSOR_MAX_RANGE` |
| Bytes per file / total | 80 KB / 300 KB | fixed |
| Reviewer timeout | 420 s | `MASTER_CODE_SENSOR_REVIEW_TIMEOUT` |

Commit: the SHA printed by `git commit` (or a HEAD commit made in the last 120 s when output was hidden). Push: the pushed range, skipping commits already reviewed after their own commit. Several `if` entries matching one command (`git commit && git push`) produce one review.

Project guidance: `claude-security-guidance.md` in `~/.claude/`, `<project>/.claude/` and its `.local.md` variant is appended (8 KB) as additive-only context; it can add checks, never suppress findings.

Optional Stop review of the session's uncommitted edits: `MASTER_CODE_SENSOR_STOP_REVIEW=1`. Off by default because agents sharing one worktree see each other's changes.

## Requirements

- python3 (stdlib only) and git.
- Layer 2 only: the `claude` CLI on PATH (or `MASTER_CODE_SENSOR_CLAUDE_BIN`). Each review costs model tokens and sends the diff and every file the reviewer reads to the configured model provider. Leave it off for code that must not leave the machine.

## Commands

```bash
S=plugins/guards/scripts/insecure-code-sensor.py
python3 $S scan src/ [--json]      # pattern layer over files; exit 1 when anything matches (pre-commit use)
python3 $S rules                   # list the 26 built-in rules
python3 $S --self-test             # 73 cases, including a fake reviewer for layer 2
```

Kill switches: `MASTER_CODE_SENSOR_OFF=1` (all), `MASTER_CODE_SENSOR_PATTERNS=0` (layer 1). State lives in `${MASTER_CODE_SENSOR_STATE_DIR:-~/.claude/code-sensor}`.

## Limits

Regex patterns see one edit at a time: multi-line calls, aliases (`from pickle import loads`) and data flow across files are out of reach; layer 2 and a full security review cover those. A pattern hit is a prompt to check, not proof of a vulnerability.
