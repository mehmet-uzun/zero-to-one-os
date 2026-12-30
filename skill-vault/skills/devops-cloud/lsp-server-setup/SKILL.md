---
name: lsp-server-setup
description: "Detect a project's languages, install and wire the right language server, and verify it with a real roundtrip. LSP kurulumu, language server, diagnostics çalışmıyor, go-to-definition için sunucu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# LSP server setup

Get code intelligence working for a project: find which languages it uses, install the matching language server (with the user's approval), declare it so Claude Code starts it, and prove it answers. Covers 20 languages; command, install hint and pitfalls per language are in [references/servers.md](references/servers.md).

Bundled files (`references/...`, `scripts/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run scripts with that directory as prefix, for example `python3 <this directory>/scripts/detect_lsp.py --help`.

## When to use

- Diagnostics, go-to-definition, find-references or rename do not work because no language server is configured or installed.
- A project uses a language whose server has never been set up on this machine.
- Choosing between competing servers (type checker versus linter, Deno versus Node) or fixing a server that starts but stays silent.

## When not to use

- Installing the language runtime, version manager or the project's dependencies: dev-environment-setup.
- Writing lint, format or CI configuration for the project: ci-pipelines; shell scripts themselves: shell-scripting.
- Terraform or other infrastructure code authoring: infra-as-code (this skill only wires `terraform-ls`).
- Building a new project skeleton: project-scaffold.

## Steps

1. **Detect (read-only).**
   ```bash
   python3 scripts/detect_lsp.py <project dir>          # report: languages, server, installed or MISSING
   python3 scripts/detect_lsp.py <project dir> --json
   ```
   First check whether a ready-made code-intelligence plugin for the language is already available in the plugin marketplace; prefer it over hand-written configuration.
2. **Choose one server per language.** Use the primary server from the report. Add the companion only on request (for Python, `ruff` runs beside the type checker, never instead of it). Alternatives and when to pick them: [references/servers.md](references/servers.md#alternatives-and-companions). Read the language's prerequisites (JDK, `compile_commands.json`, matching Zig version) before installing.
3. **Install, with approval.** Show the exact command from the report (the user's package manager, global scope), say that it downloads and runs third-party code, and wait for an explicit yes. Never pipe a download into a shell; for toolchains without a package manager (Julia, Kotlin, jdtls on Linux) point to the official install page and let the user run it. Then confirm `command -v <binary>`; if it fails, fix PATH (see the troubleshooting table) and restart the shell.
4. **Declare the server to Claude Code.** Servers are declared by a plugin: a `.lsp.json` at the plugin root, or `lspServers` in the plugin manifest. Generate the map and show it before writing:
   ```bash
   python3 scripts/detect_lsp.py <project dir> --emit-config
   ```
   Each entry allows only `command`, `extensionToLanguage` (required), `args`, `env`, `initializationOptions`, `settings`, `workspaceFolder`, `startupTimeout`, `shutdownTimeout`, `restartOnCrash`, `maxRestarts`, `diagnostics`; an unknown key stops the plugin from loading. `command` has no spaces (arguments go in `args`). Put an entry into a user-level plugin for personal use, or into the repository's plugin for a team. Add `initializationOptions` only when the default misbehaves ([references/servers.md](references/servers.md#initialization-options-worth-knowing)). Reload plugins or restart the session afterwards.
5. **Verify with a real roundtrip.**
   ```bash
   python3 scripts/verify_lsp.py path/to/file.ext                  # server picked by extension
   python3 scripts/verify_lsp.py path/to/file.ext --timeout 180    # slow first start (jdtls, Julia, elixir-ls)
   python3 scripts/verify_lsp.py path/to/file.ext --cmd <binary> <args...>   # explicit server
   ```
   Exit 0 means the server initialized and opened the file; exit 1 means it started but did not answer; exit 2 means it is not installed. Then use the editor-side check once: make a deliberate error in a scratch file and confirm Claude Code reports the diagnostic, then revert.
6. **Report** the language, server, binary path, config location, verification output, and anything left (PATH change the user must make, missing `compile_commands.json`).

## Verification

- `command -v <binary>` resolves, and `python3 scripts/verify_lsp.py <file>` exits 0 with the server's real output shown.
- The generated config contains only allowed keys and loads: after reloading plugins no validation error is reported, and a deliberate type error in a scratch file produces a diagnostic.
- Self-check of the bundled tools: `python3 scripts/detect_lsp.py --self-test` prints `self-test OK`.

## Pitfalls

- Installing the server but not putting its directory on PATH (`~/.local/bin`, `~/go/bin`, `~/.cargo/bin`, `~/.dotnet/tools`); the session must be restarted to see the new PATH.
- Two servers for one extension (for example Python type checkers) giving duplicate or conflicting diagnostics.
- The Ruby entry runs `rubocop`, not the `ruby-lsp` gem; installing only the gem leaves the server missing.
- C and C++ without `compile_commands.json`, Terraform without `terraform init`, Java without a JDK: the server starts and then reports noise or nothing.
- Declaring a command with spaces or arguments inside `command`: the entry is rejected; use `args`.
- Treating a quiet first start as a failure: some servers index for minutes; raise `--timeout` before concluding anything.
- Putting licence keys or tokens into a committed LSP config.

## References

- [references/servers.md](references/servers.md): per-language table, alternatives, initialization options, troubleshooting.
- `scripts/lsp_servers.json`: machine-readable server table used by both scripts.

## Requirements

- `python3` 3.8+ (standard library only) for `scripts/detect_lsp.py` and `scripts/verify_lsp.py`.
- The language server itself, installed through the user's package manager; this is the only step that needs network access and it needs approval.
