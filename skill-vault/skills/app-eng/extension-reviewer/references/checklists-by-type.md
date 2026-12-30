# Checklists by artifact type

Run `scripts/lint_extension.py <path>` first; it proves the mechanical items below. Everything marked (judge) needs reading.

## Skill (`<name>/SKILL.md`)

- Frontmatter parses; `name` is kebab-case and equals the directory; `description` is present, at most 1024 characters (library skills in this repo: 300), third person, states what it does and when to use it. No first or second person.
- (judge) Description triggers on what a user would actually type, in the wording they use, and names the object ("review a skill", not "before publishing" alone). Imagine three near-miss prompts that should not trigger it, and the sibling skills that would also match.
- Body 500 lines or fewer; detail lives in `references/`, one level deep, linked from the body with a stated reason to open each. No link points at a missing file; no reference links back.
- Has when to use, when not to use, numbered steps, a verification section, pitfalls.
- (judge) Knowledge delta: label each section Expert, Activation or Redundant. Delete what the model already knows (what a PDF is, how a for loop works).
- (judge) Anti-patterns are concrete NEVER statements with the reason, not "be careful".
- (judge) Freedom matches fragility: exact scripts and fixed steps for fragile operations, principles for judgment work.
- Scripts mentioned in the body, runnable, dependencies listed, with a verify command.
- Instructions are imperative; no time-bound claims ("as of 2024"); one term per concept; at least one good and one bad example where semantics are subtle.
- `allowed-tools` absent or minimal.

## Subagent (`agents/<name>.md`, or a recipe)

- Frontmatter: `name` (no `:`), `description` that says when to delegate, `tools` minimal. Missing `tools` means every tool is inherited: confirm intent.
- In a plugin, `hooks`, `mcpServers` and `permissionMode` are ignored.
- (judge) Role, input, method, output format and a stopping criterion are all present. Untrusted input (files, web, tool output) is called data, not instructions.
- (judge) Read-only agents have no write tools; a reviewer must not edit what it reviews.
- Output is a defined schema the parent can act on, and failure behaviour (what to return when blocked) is stated.

## Command (`commands/<name>.md`)

- `description` present and short; `disable-model-invocation: true` when it must only be user-invoked; `argument-hint` when it takes arguments; body uses `$ARGUMENTS`.
- (judge) Side effects (write, push, send) are gated by an explicit confirmation step.

## Hook (`hooks.json` plus script)

- Valid JSON; event names exact and case-sensitive; matcher is a real tool name or pattern; every command uses `${CLAUDE_PLUGIN_ROOT}` (or `${CLAUDE_PROJECT_DIR}`) for paths; `timeout` set.
- Referenced scripts exist and have a shebang; they read stdin JSON, fail open (exit 0 on error) unless blocking is the point, and finish fast.
- (judge) A blocking hook returns a reason the user can act on, and cannot be tricked by quoting or path tricks. Hooks do not send data off the machine.
- Test with one allowed and one blocked sample input.

## MCP config

- stdio entries have `command`; remote entries have `url` over https or wss; versions are pinned (`pkg@x.y.z`); secrets only as `${ENV_VAR}`; paths use `${CLAUDE_PLUGIN_ROOT}`.
- (judge) The server's tools match the least privilege the task needs; a sibling doc states requirements and a security note.

## Plugin

- `claude plugin validate <dir> --strict` is the authority for the manifest: run it and quote its output. The reviewer adds only what it does not cover.
- Manifest only in `.claude-plugin/`; components at the root; manifest paths start with `./`, exist, stay inside the root; `version` and the marketplace entry agree.
- Every referenced component resolves to a real file. No `node_modules`, `.DS_Store`, `.local.md` state files committed.
- (judge) Components overlap neither each other nor common sibling skills; general-purpose or router components compete for selection on every task and need a strong reason.

## Automatic block

A hard-coded secret, an absolute user path in a shipped file, invisible Unicode, a hook or script that exfiltrates data or pipes a download straight into a shell, or a component that widens its own authority (permission or sandbox bypass). Verdict is block regardless of other scores.
