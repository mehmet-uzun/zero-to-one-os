# guvenlik-kapisi-hook

Hook tabanlı koruma, izin, sandbox, onay kapısı, denetim izi

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `irreversible-action-approval` | skill (registered) | Before deleting data, bulk edits, sending, publishing, deploying, spending or changing access: prepare an approval card (target, recoverability, hash-bound consent, explicit yes, single execution)… | registered skill `z2o-os:irreversible-action-approval` (Skill tool), file `skills/irreversible-action-approval/SKILL.md` |
| `setup-audit` | workflow (registered) | Deep read-only audit of the Claude Code setup: context budget, hook and ledger health, settings and permission drift, MCP, plugins, scheduled tasks, self-host and routing health, lesson loop, supply… | Workflow tool, name `z2o-os:setup-audit` or scriptPath `<core>/workflows/setup-audit.js` (Claude Code only; elsewhere read the script) |
| `approval-relay-hook` | skill | Design a hook relay that sends permission prompts and agent questions to a phone, desktop app or chat you own and returns the answer, with silent fallback to the terminal. Onay rölesi, izin istemini… | read and follow `library/guvenlik-kapisi-hook/approval-relay-hook/SKILL.md` |
| `guard-gate-eval` | skill | Measure whether an agent guard (hook gate, permission rules, auto-approve reviewer) blocks the dangerous and passes the benign: layered labelled corpora, holdouts, zero missed-danger gate. Guard… | read and follow `library/guvenlik-kapisi-hook/guard-gate-eval/SKILL.md` |
| `guardrail-setup` | skill | Install and manage the guard layer: turn repeated corrections into enforced guard rules, add/list/enable/disable guard rules, freeze directory scope, pick a profile, write custom hooks or permission… | read and follow `library/guvenlik-kapisi-hook/guardrail-setup/SKILL.md` |
| `harness-guard-auditor` | agent | Read-only audit of an agent setup across containment, guidance, sensors and permissions: worst-session blast radius, approval fatigue, silently disabled or fail-open hooks, permission drift… | read and follow `library/guvenlik-kapisi-hook/harness-guard-auditor/SKILL.md` |
| `human-review-signoff` | skill | When a document (plan, spec, RFC, report, page) needs a named human reviewer before release: review page, sidecar feedback file, gate stays closed while a BLOCKER is open, round limit. İnsan… | read and follow `library/guvenlik-kapisi-hook/human-review-signoff/SKILL.md` |
| `sandbox-configuration` | skill | Configure the built-in Bash sandbox when command-text hooks are not enough: write and network allowlists, no unsandboxed fallback, Read/Edit deny for keys, credentials and .env, container or VM… | read and follow `library/guvenlik-kapisi-hook/sandbox-configuration/SKILL.md` |
