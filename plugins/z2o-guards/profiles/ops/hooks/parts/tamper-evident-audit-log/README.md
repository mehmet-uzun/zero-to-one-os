# tamper-evident-audit-log

Append-only, hash-chained JSONL ledger of tool calls, guard decisions, permission denials and settings changes. Editing, inserting, deleting or reordering any line breaks the chain, and `verify` names the first broken line. Content is never stored: prompts, commands, file contents and tool output appear only as sha256 digests plus metadata.

## Line format

```json
{"v":1,"seq":42,"ts":"2026-10-01T10:00:00.000Z","kind":"event","event":"PreToolUse","origin":"audit-log",
 "session":"…","agent":"main","tool":"Bash","tool_use_id":"…","argv0":"git","cmd_chars":24,
 "input_sha256":"…","prev":"<hash of seq 41>","hash":"sha256(canonical line without hash and sig)"}
```

Canonical form: `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`. `kind` is one of `genesis`, `segment` (first line after rotation, links to the previous segment), `event`, `guard` (another guard's decision), `receipt`, `checkpoint`, `circuit`, `notice`.

## What is recorded

| Hook event | Fields (no content) |
|---|---|
| SessionStart | source, cwd digest, git HEAD, permission mode; guard-hook fingerprints of settings files |
| UserPromptSubmit | prompt sha256 and length |
| PreToolUse | tool, tool_use_id, input sha256, shell argv0, file path digest and extension, MCP server; breaker decision |
| PostToolUse / PostToolUseFailure | duration, result or error sha256, interrupt flag; receipt for consequential actions |
| PermissionDenied | auto-mode denial and its rule label |
| SubagentStart / SubagentStop | subagent id and type, final message digest |
| ConfigChange | source, file digest, `weakens_guards` when hooks are removed |
| SessionEnd | reason, then a checkpoint and the head anchor |

Paths are digests by default; set `MASTER_AUDIT_PLAIN_PATHS=1` or `"plain_paths": true` to store project-relative paths.

## Receipts

A receipt line is cut only when an action is side-effecting, consequential and later-provable, all three together: outbound or remote changes (git push, publish, deploy, kubectl/helm/terraform apply, HTTP POST/PUT/DELETE, scp/ssh), destructive local commands (rm -r, reset --hard, clean -f, DROP/TRUNCATE), permission changes (chmod -R, chown -R, sudo), MCP tools with a write verb (send, create, delete, merge, pay, grant …) and edits to agent or CI configuration (`.claude/settings*.json`, hooks, agents, skills, `.mcp.json`, `.github/workflows/`, `CLAUDE.md`). Read-only and reversible calls get no receipt, so the signal does not drown.

## Signing (optional, local)

| Key | Create | Auditor needs |
|---|---|---|
| HMAC-SHA256 (stdlib) | `keygen --hmac` | the same secret (`--hmac-key FILE`) |
| Ed25519 (`cryptography` package) | `keygen --ed25519` | `ed25519.pub` only (`--pubkey FILE`) |

Keys live in `${MASTER_AUDIT_KEY_DIR:-~/.config/claude-audit}` with mode 600, apart from the ledger and never in a repository. Receipts and checkpoints are signed over their line hash. Without a key they stay unsigned; a missing key is never faked.

## Circuit breaker

Three consecutive denials for one agent (auto-mode `PermissionDenied`, or a deny another guard reports through `append_guard_decision`), or three consecutive unparseable hook payloads, open the breaker. While open, risky families (Bash/PowerShell, file writes, WebFetch, MCP write tools) get `ask`; reads continue. A successful call resets the count but not an open breaker. The user closes it with `reset-circuit`; the Bash call that runs it is itself asked while the breaker is open. An unreadable breaker file counts as open (fail-closed for decisions); a ledger write failure never blocks a tool and shows one notice per session.

## Strict profile

`MASTER_GUARD_PROFILE=strict` (or `MASTER_AUDIT_PROFILE=strict`, or `"profile": "strict"`): a `ConfigChange` that turns on `disableAllHooks`, disables the guard plugin (`z2o-guards`, `z2o-guards`, `z2o-guards`, `z2o-guards` or `z2o-os`) or lowers the hook command count is blocked (`policy_settings` changes cannot be blocked and are only logged). `verify --strict` also requires signed receipts and checkpoints, a matching head anchor and no subagent start without a stop.

## Commands

```bash
S=plugins/guards/scripts/tamper-evident-audit-log.py
python3 $S verify [--strict] [--pubkey ed25519.pub | --hmac-key hmac.key] [--json]   # 0 intact, 1 broken, 2 unreadable
python3 $S drill            # edits, deletes and truncates (from the last checkpoint) a temporary copy; verify must fail each time
python3 $S checkpoint       # head anchor now (SessionEnd writes one too)
python3 $S status           # paths, size, last seq, breaker, keys
python3 $S reset-circuit [--agent ID]
python3 $S keygen --hmac | --ed25519
python3 $S export --from 2026-09-01 --to 2026-10-01 --csv > evidence.csv
python3 $S seal | unseal    # macOS chflags uappnd; Linux prints the root-only chattr +a command
python3 $S --self-test      # 35 cases: chain, tamper, rotation, concurrency, signatures, breaker, strict
```

## Auditor procedure

1. Copy the ledger directory (all `ledger*.jsonl` and `ledger.head.json`) and the public key.
2. `verify --strict --pubkey ed25519.pub --dir COPY` must exit 0; any error line names the first broken file:line.
3. Compare the head anchor seq and hash with a value exported earlier (for example the last `checkpoint` output stored outside the machine) to rule out a rewritten tail plus anchor.
4. Run `drill --dir COPY` to show that tampering is detected.
5. Check warnings: missing earlier segments (archived), subagent starts without stops, sessions with long silent gaps, and `notice` lines saying recording was disabled.

## Limits

- Tamper-evident, not tamper-proof: someone with write access can rebuild the whole chain. External anchoring (copy the head hash elsewhere) and signatures with a key the operator does not hold raise the bar.
- Hooks can be switched off in settings or by `MASTER_AUDIT_OFF`; the off switch still writes a notice at SessionStart, and in the strict profile a settings change that removes guard hooks is blocked.
- Truncation is caught back to the last checkpoint (head anchor). Lines written after it can be cut unnoticed until the next checkpoint; `verify` warns how many lines are unanchored. SessionEnd and every 500 lines write a checkpoint.
- Rotation (at 20 MB by default) renames the segment and links the new segment to its last hash; nothing is trimmed. A sealed (append-only) ledger is not rotated.
- Other guards record decisions with `append_guard_decision(origin, decision, payload, reasons)` (import the script with importlib) or `append --origin NAME --decision deny` with the hook payload on stdin.
