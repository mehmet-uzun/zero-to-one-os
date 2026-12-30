# Sandbox settings reference

Condensed from the Claude Code sandboxing, permissions and settings documentation. Versions in brackets are the minimum Claude Code release for that behavior; check `claude --version` before relying on one.

## 1. Keys

| Key | Who can set it | Default | Effect |
|---|---|---|---|
| `sandbox.enabled` | any scope | `false` | Sandboxes Bash, PowerShell and Monitor commands and their children |
| `sandbox.failIfUnavailable` | any scope | `false` | Refuse to start when the sandbox cannot run (missing bubblewrap, unsupported platform) instead of warning and running unsandboxed |
| `sandbox.allowUnsandboxedCommands` | any scope | `true` | `false` ignores `dangerouslyDisableSandbox`: every command runs sandboxed or is in `excludedCommands` ("Strict sandbox mode" in `/sandbox` Overrides) |
| `sandbox.autoAllowBashIfSandboxed` | any scope | `true` | Sandboxed commands run without a prompt; deny rules and content-scoped ask rules such as `Bash(git push *)` still apply |
| `sandbox.excludedCommands` | any scope, merged, no managed lock | unset | Commands run outside the sandbox (still through permissions). A call stays sandboxed when it has `sudo`, `eval`, `xargs`, `cd`, a subshell, command substitution, control flow, a file redirect or a command name from a variable |
| `sandbox.filesystem.allowWrite` / `denyWrite` | any scope, merged | cwd, session temp, added dirs | Extra write paths / write blocks. `Edit` allow and deny rules are added here |
| `sandbox.filesystem.denyRead` / `allowRead` | any scope, merged | whole machine readable | Read blocks / re-opens inside a block; the narrower path wins, a deny inside a wider allow holds. `Read` deny rules are added to `denyRead` |
| `sandbox.filesystem.allowManagedReadPathsOnly` | managed only | `false` | Only managed `allowRead` entries count |
| `sandbox.filesystem.disabled` | user, managed, `--settings` | `false` | Turns the filesystem layer off, network layer stays [2.1.216] |
| `sandbox.credentials.files[]` | deny: any scope; mask: user, managed, `--settings` | none | `deny` blocks reads by sandboxed commands; `mask` shows a sentinel copy (Linux, WSL2) and the proxy injects the real value on allowed hosts; on macOS a file mask blocks the file |
| `sandbox.credentials.envVars[]` | deny: any scope; mask: user, managed, `--settings` | none | `deny` unsets the variable for sandboxed commands; `mask` swaps in a sentinel [2.1.199] |
| `sandbox.network.allowedDomains` / `deniedDomains` | any scope, merged | none pre-allowed | Hosts reachable / blocked; `*.example.com`, `host:443`, bracketed IPv6 `[::1]` [2.1.229]. `WebFetch(domain:...)` allow and deny rules feed the same lists |
| `sandbox.network.strictAllowlist` | user, managed, `--settings` | `false` | Hosts outside the allowlist are denied instead of prompting [2.1.219] |
| `sandbox.network.allowManagedDomainsOnly` | managed only | `false` | Only managed domains count; others blocked without a prompt; denied domains still merge from every scope |
| `sandbox.network.allowUnixSockets` | any scope | none (macOS blocks all) | Socket paths allowed on macOS; ignored on Linux |
| `sandbox.network.allowAllUnixSockets` | any scope | `false` | All Unix sockets; on WSL2 also re-opens launching Windows binaries |
| `sandbox.network.allowLocalBinding` | any scope | `false` | Bind localhost ports on macOS (dev servers) |
| `sandbox.network.tlsTerminate` | user, managed, `--settings` | unset | Proxy terminates TLS; required for `mask` [2.1.199, experimental] |
| `sandbox.network.httpProxyPort` / `socksProxyPort` | any scope | Claude Code's own proxy | Route through your inspecting proxy |
| `sandbox.allowAppleEvents` | user, managed, `--settings` | `false` | Lets `open` and `osascript` work on macOS but removes code-execution isolation |
| `sandbox.enableWeakerNestedSandbox` | any scope | `false` | Linux inside an unprivileged container; exposes process info. Only when the container is the boundary |
| `sandbox.enableWeakerNetworkIsolation` | any scope | `false` | macOS trust service for Go CLIs behind a MITM proxy; opens an exfiltration path |
| `sandbox.ignoreViolations` | any scope | unset | Hides violation reports for expected probes; access stays blocked |
| `permissions.blockReadsOutsideWorkingDirectories` | any scope; `true` anywhere wins | unset | File tools refuse reads outside working dirs; with the sandbox on, sandboxed commands lose read access to home and mounted volumes [2.1.257] |
| `permissions.disableBypassPermissionsMode` | any scope | unset | `"disable"` blocks `bypassPermissions` |

## 2. Who can loosen what

- Boolean keys take the value from the highest-precedence scope that sets them: managed, then CLI flags, then local, then project, then user. A repository's `.claude/settings.json` can therefore set `sandbox.enabled: false` or `allowUnsandboxedCommands: true` for that repository and override your user file. Only managed settings pin a boolean.
- Array keys merge across every scope, so any scope can append `excludedCommands`, `allowWrite` or `allowedDomains`. Locks: `allowManagedReadPathsOnly` for `allowRead`, `allowManagedDomainsOnly` for domains. `excludedCommands` has no lock.
- Deny entries (`denyRead`, `denyWrite`, `credentials` deny, `deniedDomains`) only narrow and merge from every scope; no scope can remove another scope's deny.
- When managed settings configure `sandbox.filesystem` or list a `credentials.files` deny entry, only managed settings can set `filesystem.disabled`. `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` keeps filesystem isolation on regardless.
- `--setting-sources` that excludes project or local drops their `sandbox.filesystem`, `Edit` rules, `Read` deny rules and `credentials` entries [2.1.246].

## 3. Path syntax

| Where | Absolute | Home | Relative |
|---|---|---|---|
| `sandbox.filesystem.*`, `credentials.files[].path` | `/tmp/build` (or `//tmp/build`) | `~/.kube` | `./out`: project root in project settings, `~/.claude` in user settings |
| `Read(...)` / `Edit(...)` rules | `//etc/hosts` | `~/.ssh/**` | `/src/**`: anchored at the settings source (project root in project settings, `~/.claude` in user settings); `src/**` or `./src/**`: current directory |

- A bare filename rule such as `Read(.env)` matches at any depth under the current directory. A deny rule with one directory segment (`Read(secrets/**)`) also matches nested copies; `Read(/secrets/**)` matches only the anchored one.
- `!` patterns carve exceptions out of earlier rules in the same file only: `Read(.env.*)` then `Read(!.env.example)`.
- Trailing slash and trailing `/**` are stripped in sandbox paths [2.1.224; older versions passed a trailing slash through and the deny did not hold].
- Write lists on Linux and WSL2 skip entries with `*`, `?` or `[`; read lists accept wildcards on every platform.

## 4. Credentials

- Default sandbox read access includes `~/.aws/credentials` and `~/.ssh`. There is no built-in deny list: list each file or directory.
- Directories cannot be masked; write them as `deny`. `mask` falls back to `deny` for directories, globs, files over 8 MiB or non-UTF-8 files.
- Masking needs `network.tlsTerminate` and the host in `allowedDomains`; `injectHosts` limits where the real value goes. Mask `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` together so the proxy can re-sign.
- `sandbox.credentials` covers sandboxed Bash only. `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` strips credentials from every subprocess (it also turns auto-allow off).
- Read deny rules cover Claude's file tools, recognized Bash file commands (`cat`, `head`, `tail`, `sed`, `tee`) and redirect targets, but not `grep -r` from a parent or a script that opens files itself. That gap is what `credentials` and `denyRead` close.

## 5. Protected paths

Inside writable directories the sandbox still blocks writes to: `.claude` settings files, `.claude/skills`, `.claude/agents`, `.claude/commands`, `.claude/hooks`, `.claude/workflows`, `.mcp.json` (working directory and parents); shell startup files, `.gitconfig`, `.vscode`, `.idea`, `.git/hooks`, `.git/config` (working directory); files that would turn the directory into a bare repository; most of `~/.claude`, `~/.claude.json`, `.credentials.json`. No `allowWrite` or `Edit` allow rule lifts them; only `filesystem.disabled` does. Consequence: a sandboxed command cannot apply a settings change; the user or an approved Edit does.

## 6. Platform setup

- macOS: Seatbelt, nothing to install. Apple Events blocked (`open`, `osascript` fail with `-600`).
- Linux and WSL2: `sudo apt-get install bubblewrap socat` or `sudo dnf install bubblewrap socat`. Optional seccomp filter for Unix socket blocking: `npm install -g @anthropic-ai/sandbox-runtime`. Restart Claude Code after installing.
- Ubuntu 24.04+: if `sysctl kernel.apparmor_restrict_unprivileged_userns` prints `1`, add an AppArmor profile for `/usr/bin/bwrap` with `userns` and reload AppArmor (the docs give the exact profile).
- WSL1 and native Windows: unsupported. Use WSL2, a container or a VM.

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| Host not allowed | Approve once, or add the narrow host to `allowedDomains`; never `*` |
| `jest` hangs | `jest --no-watchman` |
| Go CLIs (`gh`, `gcloud`, `terraform`) fail TLS on macOS | `excludedCommands` for that tool; `enableWeakerNetworkIsolation` only with a MITM proxy and custom CA |
| `docker` fails | `excludedCommands: ["docker *"]`; note the commands now run outside the sandbox |
| `open`/`osascript` error `-600` | Run the tool outside the sandbox via `excludedCommands`; `allowAppleEvents` only if you accept losing code-execution isolation |
| `git merge`/`checkout` "unable to unlink old" | A protected path or `denyWrite` entry; run that git command yourself |
| bwrap "Can't mount proc" in a container | `enableWeakerNestedSandbox` only if the container is the isolation boundary |
| 0-byte read-only files at `.claude` paths (Linux) | Stale masks from a killed session; `claude doctor` lists them; remove with no session running |
| Tool must write outside the project | `filesystem.allowWrite` for that path, not `excludedCommands` |

## 8. Isolation beyond the built-in sandbox

The built-in sandbox covers Bash, PowerShell and Monitor and their children. Read, Edit, Write, WebFetch, MCP servers and computer use follow permission rules instead. Use a stronger boundary when:

- you run `bypassPermissions` or long unattended sessions: run Claude Code in a dev container (non-root user) or a VM; `--dangerously-skip-permissions` is refused as root outside a recognized sandbox;
- you need the whole process wrapped, MCP servers included: `@anthropic-ai/sandbox-runtime` applies the same Seatbelt or bubblewrap primitives to any process;
- you run `claude -p` in a repository you did not write: `--setting-sources user` (ignore its settings and `.mcp.json`), or `--bare` (no project hooks, skills, commands, agents, plugins or `.mcp.json`), and `--settings '{"disableAllHooks": true}'` (a user-file setting alone can be overridden by the project); `disabledMcpjsonServers` rejects a named `.mcp.json` server.

Inside a container, keep the built-in sandbox on as an inner layer when bubblewrap works; with `enableWeakerNestedSandbox` the container is the real boundary.
