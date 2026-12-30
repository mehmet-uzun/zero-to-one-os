# Frontmatter reference (Claude Code, current)

## Contents
1. Skill fields
2. Choosing the invocation mode
3. Subagent fields
4. Naming rules and budgets

Claude Code reads frontmatter only when `---` is the very first line. Unknown keys are ignored silently, so a misspelled or wrongly cased key fails without an error. If the YAML does not parse, the skill still loads with no fields set: check with `scripts/skill_lint.py`. Quote any value that holds `: ` (parse error) or ` #` (the rest is read as a comment and silently dropped).

## 1. Skill fields
| Field | Use |
|---|---|
| `name` | Display name; defaults to the directory name. Keep identical to the directory. Lowercase, digits, hyphens, at most 64 characters. `synced` is reserved. |
| `description` | What it does and when to use it. Put the key use case first: `description` plus `when_to_use` is truncated at 1,536 characters in the listing. Portable limit 1,024. |
| `when_to_use` | Extra trigger phrases or example requests; counts toward the 1,536 cap. |
| `argument-hint` | Autocomplete hint, e.g. `[issue-number]`. |
| `arguments` | Named positional arguments for `$name` substitution. |
| `disable-model-invocation` | `true`: only the user can invoke (`/name`). Removes the skill from the model's listing (zero context load), and blocks preloading into subagents and scheduled-task use. |
| `user-invocable` | `false`: hidden from the `/` menu, only the model invokes it (background knowledge). |
| `allowed-tools` | Tools usable without a prompt during the invoking turn only. Bash rules may use `${CLAUDE_SKILL_DIR}`, so a bundled script runs without prompting: `Bash(${CLAUDE_SKILL_DIR}/scripts/x.sh *)`. |
| `disallowed-tools` | Tools removed while the skill is active (autonomous skills that must never ask questions). |
| `model`, `effort` | Per-skill override for the current turn; `inherit` keeps the session model. `effort`: low, medium, high, xhigh, max. |
| `context: fork` + `agent` | Run in a forked subagent (an isolated context); `agent` names the subagent type. `background: false` waits for the result in the same turn. Use for noisy or long tasks whose output should be summarized, not for guidance skills. |
| `paths` | Glob patterns: the skill auto-loads only when working with matching files. |
| `hooks` | Hooks registered while the skill is active. |
| `shell` | `bash` (default) or `powershell` for inline shell blocks. |
| `metadata`, `license`, `compatibility` | Free-form map, license, environment notes (at most 500 characters). Not acted on by Claude Code. |

Substitutions inside the body: `$ARGUMENTS`, `$0`/`$1`, `$name`, `${CLAUDE_SKILL_DIR}`, `${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}`, plus plugin variables in plugin skills. Escape a literal `$1` as `\$1`. Dynamic context: an inline shell injection (an exclamation mark followed by a backticked command) runs before the model sees the skill and injects the output.
Outside Claude Code (claude.ai upload, Skills API, other clients of the Agent Skills spec) only `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` are honored; every other field makes the skill Claude Code-specific. Repo-wide spec check: `python3 tools/skill-spec-check.py plugins` (`--report` counts the Claude Code-only fields).

## 2. Choosing the invocation mode
| Mode | Set | Cost | Pick when |
|---|---|---|---|
| Model-invoked (default) | keep `description` trigger-rich | permanent listing load | the model must reach it on its own, or another skill must |
| User-invoked | `disable-model-invocation: true`; description becomes a one-line human summary | zero listing load, costs the human's memory | it only ever runs by hand: deploy, release, anything with side effects the user wants to time |
| Model-only | `user-invocable: false` | listing load | background knowledge not meant as a command |
| Router | one user-invoked skill that names the others and when to reach for each | one entry to remember | many user-invoked skills pile up; it can only hint, never fire them |

Shared reference needed by several user-invoked skills cannot live in one of them (no descriptions, no cross-firing): put it in a plain file outside the skill system and point at it.
Sensitive actions alone are not a reason to make a skill user-invoked: keep it discoverable and require authorization immediately before the mutation.

## 3. Subagent fields
Subagent files live in `agents/<name>.md` (project, user or plugin). Only `name` and `description` are required.
| Field | Notes |
|---|---|
| `name` | Lowercase letters, digits, hyphens; 3-50 characters; no `:`; avoid generic names (`helper`, `default`, `worker`, `explorer`). |
| `description` | When the main agent should delegate. Phrase as "Use when ..." with 2-4 trigger scenarios; say when NOT to use it. |
| `tools` / `disallowedTools` | Least privilege. Read-only analysis: Read, Grep, Glob. Generation: add Write, Edit. Testing: add Bash. Omitting `tools` inherits everything. |
| `model` | `sonnet`, `opus`, `haiku`, `fable`, a full model id, or `inherit`. Optional; default inherits. Set only when the job needs a specific capability or cost tier. |
| `permissionMode` | default, acceptEdits, auto, dontAsk, bypassPermissions, plan. Ignored for plugin subagents. |
| `maxTurns` | Stops a runaway loop; output is marked partial. |
| `skills` | Skills preloaded in full at startup (not only descriptions). |
| `mcpServers`, `hooks`, `memory` | Scoped servers, lifecycle hooks, persistent memory scope (user, project, local). Ignored for plugin subagents where the platform docs say so. |
| `isolation: worktree` | Runs in a temporary git worktree; cleaned up if nothing changed. |
| `color` | red, blue, green, yellow, purple, orange, pink, cyan. Older lists naming magenta are outdated. |
| `background`, `effort`, `omitClaudeMd`, `initialPrompt` | Background execution, effort level, skip CLAUDE.md for self-contained delegation, first auto-submitted turn when run as the main agent. |

## 4. Naming rules and budgets
- Name by what you do or the core insight, verb first when it fits (`condition-based-waiting`, not `async-test-helpers`); gerunds work for processes.
- Registered (always listed) skills and agents in this repository: description at most 200 characters, short English plus 2-4 Turkish key phrases. Library entries: the description is the trigger itself, at most 300 characters.
- SKILL.md at most 500 lines, ideally about 8 KB so portable harnesses do not truncate it; everything conditional goes to `references/`.
- Content stays in context across turns once a skill loads: every line is a recurring cost.
