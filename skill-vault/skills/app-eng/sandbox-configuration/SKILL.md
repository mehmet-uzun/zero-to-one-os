---
name: sandbox-configuration
description: "Configure the built-in Bash sandbox when command-text hooks are not enough: write and network allowlists, no unsandboxed fallback, Read/Edit deny for keys, credentials and .env, container or VM option. Sandbox kur, komut yalıtımı, ağ ve yazma izin listesi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Sandbox configuration

Turn on and tune Claude Code's built-in OS-level Bash sandbox so file and network limits hold even when a command slips past text-matching hooks and permission rules, then prove the boundary with a before and after probe.

## Why hooks and rules are not enough

Hooks and `Bash(...)` rules read the command text. The sandbox restricts the running process and its children, whatever the text said.

| Gap in text checks | Example | Closed by |
|---|---|---|
| Rule matches the text, not the program | `/bin/rm -rf x`, `sh -c 'curl ...'`, `git -C . push` | sandbox write and network layers |
| A program opens files itself | `python tool.py` reads `~/.aws/credentials`; `grep -r token .` | `credentials` deny, `denyRead` |
| A gate hook times out or exits 1 | timed-out PreToolUse command hook: the call proceeds | sandbox (it does not fail open) |
| A gate hook never starts | wrong script path, exit 127: non-blocking error, gate silently off | sandbox |
| Model retries outside the boundary | `dangerouslyDisableSandbox` retry | `allowUnsandboxedCommands: false` |

Keep the hooks: they explain refusals and ask before outbound actions. The sandbox is the wall behind them.

## When to use

- The agent runs Bash with auto-approve, auto mode or long unattended sessions and only hooks or permission rules guard it.
- Credentials live in the home directory or the environment, where any sandboxed or unsandboxed command can read them.
- You want fewer prompts without losing safety: auto-allow inside a known boundary.
- `guardrail-setup` picked the sandbox profile, or `harness-guard-auditor` ranked "containment open" first.
- An organization needs the same policy on every machine.

## When not to use

- Limiting Read, Edit, WebFetch, MCP or subagent tools: those follow permission rules, not the sandbox. Use `guardrail-setup`.
- Reviewing an existing setup without changing it: `harness-guard-auditor`.
- Blocking specific commands with a clear message: the risky-action and protected-path gate hooks.
- Native Windows or WSL1: unsupported; see "Container or VM" below.

## Requirements

- Claude Code on macOS (Seatbelt, nothing to install), Linux or WSL2 (`bubblewrap` and `socat`; optional seccomp filter from `npm install -g @anthropic-ai/sandbox-runtime` for Unix socket blocking). Several keys need recent versions; [references/settings-keys.md](references/settings-keys.md) lists them.
- `python3` 3.8+ for `scripts/merge_settings.py` (standard library only).
- `bash` for `scripts/sandbox_probe.sh`; `curl` only for network checks.

## Profiles

Starting points in `profiles/`. Copy one to a temp path and adapt it; do not edit the skill's copies.

| Profile | Target file and scope | What it sets |
|---|---|---|
| `user-baseline.json` | `~/.claude/settings.json`, user | sandbox on, no unsandboxed retry, credential directories and files denied to sandboxed commands, `Read` deny for those paths plus `.env`, `.env.*` (examples exempt) and key files, bypass mode disabled |
| `project-secrets.json` | `.claude/settings.json`, project (committed) | sandbox on for the repository, `denyRead ./secrets`, `Read` deny for `.env` files and `/secrets/**` |
| `strict-network.json` | `~/.claude/settings.json`, user | hosts outside the allowlist denied instead of prompted; npm and PyPI pre-allowed |
| `managed-org.json` | `managed-settings.json`, managed | sandbox required (`failIfUnavailable`), strict mode, credential denies, domains and read paths locked to managed values |

A `Read` deny rule also blocks Edit and Write on that path, and Claude Code adds `Read` deny rules to the sandbox `denyRead` list, so one rule covers the file tools and sandboxed commands. NotebookEdit is not covered; add an `Edit(...)` deny for paths no tool may change.

## Steps

1. **Map the gap.** List what guards Bash today (hooks, `permissions` rules, mode) and which rows of the table above apply. If the real exposure is Read, Edit or MCP tools, stop here and use permission rules.
2. **Check the platform.** Run `/sandbox`. Only a Dependencies tab means a package is missing: install it and restart. On Ubuntu 24.04+ check the AppArmor note in the reference.
3. **Record the before state.** Through the Bash tool, run:
   ```bash
   bash "<skill-dir>/scripts/sandbox_probe.sh" --defaults
   ```
   Keep the output. It prints PASS, FAIL or SKIP per check and never prints file contents or variable values.
4. **Choose scope and profile.**
   - Personal machine: `user-baseline`, plus `strict-network` when the network should be closed by default.
   - Shared repository: add `project-secrets`. Project and local files override user booleans, so a repository can switch `sandbox.enabled` off for itself; only managed settings pin a boolean.
   - Organization: `managed-org` through MDM or server-managed settings. One machine can pin its own policy with an on-disk managed settings file, which needs admin rights.
   - One session: `claude --settings '{"sandbox": {"enabled": true, "allowUnsandboxedCommands": false}}'`.
5. **Adapt the copy.** Add `filesystem.allowWrite` for tools that must write outside the project (for example `~/.kube`, a build cache). Add only the hosts the work needs to `network.allowedDomains`. For a tool that must authenticate, drop its `deny` entry or use `mask`: environment variables on every platform with `network.tlsTerminate`; credential files on Linux and WSL2 only (on macOS a file mask blocks the file).
6. **Dry-run the merge.**
   ```bash
   python3 "<skill-dir>/scripts/merge_settings.py" --profile "${TMPDIR:-/tmp}/profile.json" \
       --target ~/.claude/settings.json --scope user
   ```
   Read every `IGNORED` (the scope cannot set that key), `WIDENS`, `RISK` and `LOOSENS` line, then the diff. A loosening change is refused unless the user asked for it (`--allow-loosen`). Show the user the diff.
7. **Apply with consent.** Settings files are protected paths: a sandboxed command cannot write them, by design. Either the user runs the same command with `--apply` in a terminal, or write the `--out` file over the target with the editor tool after the user approves. Note the backup path and the printed rollback command.
8. **Reload and read back.** Filesystem lists apply to the running session; start a new session for the other keys. In `/sandbox`, check the Config tab (resolved values, "Denied within allowed") and the Overrides tab ("Strict sandbox mode" when `allowUnsandboxedCommands` is `false`).
9. **Record the after state** with expectations that match the profile, through the Bash tool:
   ```bash
   bash "<skill-dir>/scripts/sandbox_probe.sh" --defaults \
       --allow-write ~/.kube --net-allow registry.npmjs.org --net-deny example.com \
       --env-unset NPM_TOKEN
   ```
   Every check must be PASS. On FAIL, fix the configuration, not the expectation. In Manual mode a `--net-deny` host may raise an approval prompt; answer No.
10. **Tune breakage one change at a time** with the troubleshooting table in the reference: a narrow `allowWrite` before `excludedCommands`, a named host before a wildcard. Re-run the probe after each change.
11. **Hand off**: files and keys changed, probe output before and after, rollback command, and the residual risks still open (allowed domains, excluded commands, `!` shell-mode commands run unsandboxed, non-Bash tools outside the sandbox).

## Container or VM

The built-in sandbox covers Bash, PowerShell and Monitor only. Move the whole session into a dev container (non-root user) or a VM when you run `bypassPermissions` or unattended jobs, when MCP servers must be isolated too, or when the repository is untrusted. `@anthropic-ai/sandbox-runtime` wraps a whole process with the same primitives. For `claude -p` in a repository you did not write, start with `--setting-sources user` or `--bare`, plus `--settings '{"disableAllHooks": true}'`. Details: section 8 of the reference.

## Verification

- `sandbox_probe.sh` after the change: every check PASS, and the before and after outputs differ exactly where the profile intended.
- `/sandbox` Config shows `enabled` and the expected lists; Overrides shows strict mode when intended.
- A command that touches a denied path or host fails with a sandbox violation naming it, instead of running.
- `claude doctor` reports no sandbox warnings (unreliable domain spellings, `injectHosts` that never match, stale mask files).
- The backup file exists and the rollback command is in the hand-off.

## Pitfalls

- **Silent fallback.** Missing dependencies mean commands run unsandboxed with only a warning. Set `failIfUnavailable: true` where the sandbox is a requirement.
- **Escape hatch left open.** `allowUnsandboxedCommands` defaults to `true`; the model may retry outside the sandbox with a prompt. Set `false` for unattended work.
- **Default read is the whole machine,** credentials included. Without `credentials` or `denyRead` entries the sandbox protects writes and network only.
- **`excludedCommands` is not a boundary.** It merges from every scope with no managed lock; `bash *`, `python *` or `*` there removes the sandbox.
- **Broad domains leak.** `github.com` or a cloud storage wildcard is an upload path, and the proxy decides on the hostname without inspecting TLS, so domain fronting is possible. Allow narrow hosts; inspect with your own proxy if the threat model needs it.
- **Unix sockets.** `/var/run/docker.sock` in `allowUnixSockets` is host control.
- **Writable startup files.** An `allowWrite` covering shell startup files, a directory on `PATH` or `~/.claude` lets a command widen its own access next time. `filesystem.disabled` removes that protection entirely.
- **Weakening switches.** `allowAppleEvents`, `enableWeakerNestedSandbox` and `enableWeakerNetworkIsolation` each trade isolation for compatibility; record why if you set one.
- **Two path syntaxes.** Sandbox paths use `/abs` and `./rel`; `Read` and `Edit` rules use `//abs` and `/anchored`. A rule written in the wrong syntax protects a different place.
- **User file overridden.** A project or local settings file can switch user booleans back; check the repository's `.claude/settings*.json` when the probe disagrees with your user file.
- **Linux write wildcards.** `allowWrite` and `denyWrite` entries with `*` are skipped on Linux and WSL2.
- **Reports hidden, not access.** `ignoreViolations` silences reports; it does not allow anything, but it also hides probes you might want to see.
- **`.env.example` blocked too.** The `!` exceptions apply to the file tools; if a sandboxed command still cannot read an example file, read it with the Read tool or drop the `.env.*` pattern for that repository.

## References

- [references/settings-keys.md](references/settings-keys.md): every sandbox key with scope and default, who can loosen what, path syntax, credentials deny and mask, protected paths, platform setup, troubleshooting, isolation beyond the built-in sandbox.
- `profiles/*.json`: the four starting profiles.
- `scripts/merge_settings.py`: `--help` for options. `scripts/sandbox_probe.sh`: `--help` for options.
- Tests: `python3 -m unittest discover -s tests -v` from this folder.
