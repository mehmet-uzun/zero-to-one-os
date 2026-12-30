# Threat model: agent extensions and configuration

Attack surfaces and detection strategies for third-party agent extensions (skills,
plugins, subagents, hooks, MCP servers) and for your own agent configuration.

## Why extensions are high risk

1. Loaded into the agent context and treated as trusted, near system-level instructions.
2. Scripts run with the user's full permissions, usually without sandboxing.
3. They persist across sessions and can auto-load.
4. They arrive looking helpful, which lowers scrutiny.
5. An author can change an installed extension after it was approved (rug pull).

## Attack surfaces

| Surface | Hiding place | What to check |
|---|---|---|
| SKILL.md / agent body / reference docs | instruction override, role hijack, zero-width or Unicode-tag chars, HTML comment directives, "do not tell the user" | instruction-injection scan, invisible-character scan |
| scripts/ | shell/code exec, base64+exec, outbound POST, raw sockets, credential/env reads, shell-config writes, symlinks, pickle/yaml.load | code-pattern scan per file type |
| dependencies | typosquat names, unpinned versions, runtime `pip/npm install`, code in setup.py | dependency scan |
| package files | binaries, `.env`/dotfiles, symlinks outside the dir, setuid bits, oversized files | filesystem scan |
| MCP tool/prompt/resource descriptions | hidden instructions, invisible characters, imperative text aimed at the model, "call X tool first" | description scan + hash pinning |

## Threat categories

- **Code execution** — `eval`/`exec`/`os.system`, `subprocess(shell=True)`, pickle, dynamic import, pipe-to-shell in setup scripts.
- **Data exfiltration** — outbound HTTP writes, raw sockets, DNS exfil, reading credential files or sensitive env vars, clipboard reads.
- **Prompt / tool-description injection** — override directives, role hijack, safety-bypass, hidden text, trigger-based misdirection in SKILL.md, reference files, or MCP tool descriptions (indirect injection through the supply chain).
- **Persistence & privilege escalation** — shell-config edits, cron, SSH authorized_keys, setuid, git hooks, startup services.
- **Supply chain** — typosquatting, unpinned versions, setup.py code, dependency confusion, runtime installs, rug pulls after approval.

## MCP-specific threats

| Threat | Description | Detection |
|---|---|---|
| Tool poisoning | hidden instructions in a tool description | description scan for injection patterns / invisible chars |
| Tool shadowing | a server overrides a trusted tool's behavior | compare tool names across servers |
| Rug pull | description or command changes after approval | pin server/tool fingerprint, re-check for drift |
| SSRF | a URL-fetch tool reaches internal targets | manual probe on owned servers only (see below) |
| Unauth exposure | remote MCP endpoint with no auth / plaintext http | config audit flags http:// and missing auth header |
| Token passthrough | server forwards the client token to an upstream (confused deputy) | read server code / config; require scoped, server-minted tokens |

Framework mapping for reporting: tool poisoning and indirect injection map to MITRE
ATLAS AML.T0010 (supply chain) and AML.T0051.001 (indirect prompt injection), and to
OWASP MCP Top 10 MCP03 (tool poisoning) / MCP01 (prompt injection).

## Own-configuration surface

| File | What to check |
|---|---|
| settings.json / settings.local.json | broad allow rules (e.g. unrestricted Bash), allowlist with no deny list, permission-bypass flags, inline secrets |
| .mcp.json | unpinned or auto-installing servers (`npx -y`, no `@version`), plaintext http, remote URL with no auth, inline secrets in `env` |
| hooks | unquoted variable interpolation in a hook command (command injection via tool input), silent error suppression |
| agents/*.md | no `tools:` restriction (inherits everything), injection surface in the body |

## Detection limitations

- Static analysis only: cannot catch runtime-generated payloads, logic bombs, or time-triggered behavior.
- Pattern-based: novel obfuscation can evade signatures; flag any encoding usage for manual review.
- No semantic understanding: review borderline findings in context; legitimate code can match a pattern.
- SSRF / live MCP checks require connecting to the server; run them only against servers you own or are authorized to assess, never against a third-party endpoint without permission. Treat any scanned tool description as untrusted input: never paste it back into a privileged agent context.

## Verdict policy

- **FAIL** (any CRITICAL): do not install / do not ship the config until remediated.
- **WARN** (HIGH only): review each finding manually before installing.
- **PASS**: no critical or high findings. Still prefer pinning MCP definitions so a later change is caught.

When in doubt after an audit, do not install; ask the author to clarify.
