---
name: plugin-packaging
description: "Use when packaging skills, agents, hooks or commands into an installable plugin: scaffold, plugin.json, marketplace entry, version bump, settings, validate/eval gate. Plugin oluştur, plugin paketle, marketplace kaydı, sürüm artır."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Plugin packaging

Turn finished components into an installable, versioned plugin and keep the manifest, the marketplace entry and the index in sync. Scope is packaging and distribution only: writing a skill, hook or MCP config is done in their own methods, and reviewing a finished artifact belongs to the extension-reviewer recipe.

Paths such as `scripts/...` and `references/...` are relative to the directory that holds this SKILL.md.

## When to use

- Bundling skills, agents, hooks, commands or MCP servers into one plugin.
- Writing or fixing `.claude-plugin/plugin.json`, a marketplace entry, or component paths.
- Releasing: version bump, local install test, CI gate.
- Adding per-project settings or `userConfig` to a plugin.

## When not to use

- Authoring a single skill's content or testing one skill's triggering (use the skill authoring and eval methods).
- Reviewing quality of a plugin before publishing: use extension-reviewer.
- Publishing, pushing or announcing: that is a separate approved action, not part of packaging.

## Requirements

- python3 standard library for `scripts/scaffold_plugin.py` and `scripts/bump_version.py` (each has `--self-test`).
- The platform CLI for `claude plugin validate` and, optionally, `claude plugin eval`. No paid service.

## Steps

1. **Discover.** Write one sentence of purpose and the target users. If it is unclear, ask: what problem, who uses it, when does it trigger, is there a similar plugin to extend instead?
2. **Plan components.** Table of type, count, purpose. Prefer `skills/<name>/SKILL.md` for both model-triggered knowledge and user-invoked actions; `commands/` is legacy but still loads. Agents for isolated autonomous tasks, hooks for event automation, MCP for external services. Confirm the plan before building. Components from other methods (hook, MCP, skill) are written there; this skill only places them.
3. **Design details.** For each component list what is still undecided: skill triggers and arguments, agent proactive or explicit and its tools, hook events and block-or-warn, MCP transport and auth, settings fields and defaults. Resolve all before writing. If the answer is "whatever is best", propose specifics and get a yes.
4. **Scaffold.**
   ```bash
   python3 scripts/scaffold_plugin.py NAME --marketplace-root . --description "..." --author-name "..." --keywords a,b
   ```
   Creates `plugins/NAME/.claude-plugin/plugin.json`, `skills/`, a README stub, a `.gitignore`, and registers an entry in `.claude-plugin/marketplace.json`. It refuses duplicates and non-kebab-case names.
5. **Place components** at the plugin root, never inside `.claude-plugin/`: see [layout and manifest rules](#layout-and-manifest-rules).
6. **Validate.** `claude plugin validate ./plugins/NAME --strict` is the authoritative manifest check (warnings fail under `--strict`). Then run the extension-reviewer recipe for the judgment layer.
7. **Test locally.** Load without installing: start a session with `--plugin-dir ./plugins/NAME`, or add the marketplace (`/plugin marketplace add <path>`) and install. Check: skills trigger on their phrases, user-invoked ones run as `/NAME:skill`, hooks fire (`claude --debug`), MCP servers connect (`/mcp`). Reinstall after changes.
8. **CI gate.** Run `claude plugin validate . --strict` on every change. If the plugin has trigger-sensitive skills, add eval cases under `evals/` and run `claude plugin eval`, which runs each prompt with and without the plugin, grades it, and exits non-zero below a threshold. Also fail CI on drift between source and any generated or indexed artifact.
9. **Release.** `python3 scripts/bump_version.py NAME patch|minor|major --marketplace-root .` bumps `plugin.json` and the marketplace entry together and refuses if they already disagree. patch = fixes and docs, minor = new components, major = breaking change. Write the change in the README or changelog. Pushing and announcing need explicit approval.

## Layout and manifest rules

- `.claude-plugin/plugin.json` is the only file inside `.claude-plugin/`. `skills/`, `agents/`, `commands/`, `hooks/hooks.json`, `.mcp.json`, `workflows/`, `scripts/` sit at the plugin root. The manifest is optional, but `name` (kebab-case) is required when present.
- Auto-discovery: each `skills/<name>/SKILL.md`, each `agents/*.md`, `commands/*.md`, `hooks/hooks.json`, `.mcp.json` loads without being listed.
- Manifest component keys: `commands`, `agents`, `outputStyles`, `workflows` replace their default folder; `skills` adds to `skills/`; `hooks`, `mcpServers` merge with their default file. Every path starts with `./`, must exist and must resolve inside the plugin root (no `..`). `agents` takes `.md` files, not directories.
- Portable paths: use `${CLAUDE_PLUGIN_ROOT}` for bundled scripts in hook commands, MCP args and skill bodies; `${CLAUDE_PLUGIN_DATA}` for caches and installed dependencies that must survive updates; `${CLAUDE_PROJECT_DIR}` for project files. Never write state under the plugin root. In hook shell commands quote the variable or use exec form with `args`.
- `${user_config.KEY}` is rejected in shell-form hook commands; use exec form `args` or read `CLAUDE_PLUGIN_OPTION_<KEY>`.
- A `CLAUDE.md` at the plugin root is not loaded; put context in a skill.
- Plugin subagents ignore `hooks`, `mcpServers` and `permissionMode` frontmatter (security): put hooks in `hooks/hooks.json`.
- Setting `version` pins users to it until it changes: bump on every release or omit it deliberately. The manifest version overrides the marketplace entry's.
- Components are namespaced by plugin name (`NAME:skill`).
- Per-project settings and state: [references/plugin-settings.md](references/plugin-settings.md).

## Index, buckets and trust

- Keep three buckets: promoted (in the manifest and the router or index), trial (present but not shipped), deprecated (kept out of both). Only promoted components are registered.
- Label each component user-invoked or model-invoked; user-invoked ones set `disable-model-invocation: true`.
- Any router, index or README table that lists components must be regenerated on every add, rename or removal. A stale index that routes to nothing is worse than none.
- Trust level comes from content, not claims: a component that ships `scripts/` needs a review gate before release; prefer Markdown-only components when the script adds little.
- Several harnesses: keep one source of truth, generate the per-harness artifacts, never edit generated files by hand, and let CI fail on drift. Keep any root context file short, as a table of contents. Manifests for Claude, Codex and Cursor, the Codex marketplace file, `agents/openai.yaml` and the version-parity test: [references/multi-harness.md](references/multi-harness.md).

## Verification

- `claude plugin validate ./plugins/NAME --strict` prints "Validation passed".
- `python3 scripts/bump_version.py NAME patch --dry-run` shows the same old version for manifest and entry (no drift).
- Local install: each component demonstrably loads (trigger phrase, slash command, hook debug line, `/mcp`).
- No absolute user paths or secrets: grep the plugin for `/Users/`, `/home/`, `sk-`, `ghp_`.
- Multi-harness: every manifest reports the same `version` (test, or `--check-manifests` of the skill lint script).
- Validator hygiene: one validator serves every query path (doctor, capability check, CI), and a step command's `argv[0]` is resolved case-sensitively before it runs and must match exactly.

## Pitfalls

- Putting `skills/` or `hooks/` inside `.claude-plugin/`: nothing loads.
- Setting a manifest key such as `commands` and forgetting it replaces the default folder.
- Hardcoded paths, or script paths resolved against the working directory instead of `${CLAUDE_PLUGIN_ROOT}`.
- Bumping only one of the two version fields.
- Writing caches into `${CLAUDE_PLUGIN_ROOT}`; they vanish on update.
- Treating validate as a quality review: it checks structure, not trigger quality or safety.
- Two checks over the same data with different rules: one passes an unresolved `{placeholder}` argv as clean, the other catches it. Share a single validator.
- Running a step command through a case-insensitive file system lookup: `Read` resolves to `/usr/bin/read`, exits 0 and reports a false success. Match the exact name before running.
- Copying a vendor manifest wholesale: its `mcpServers` URL, author, e-mail and icons are not yours.
