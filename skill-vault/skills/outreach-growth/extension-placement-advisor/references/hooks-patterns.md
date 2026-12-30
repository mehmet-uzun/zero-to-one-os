# Hook patterns

Hooks run commands on tool events and fit enforcement that must happen every time without judgment. Detect the signal, then recommend the hook; look up tooling for frameworks not listed here.

| Detection | Hook |
|---|---|
| Prettier config | PostToolUse on Edit/Write: format |
| ESLint config | PostToolUse on Edit/Write: auto-fix |
| Ruff or Black config | PostToolUse: format and lint Python |
| `go.mod` | PostToolUse: gofmt |
| `Cargo.toml` | PostToolUse: rustfmt |
| `tsconfig.json` | PostToolUse: `tsc --noEmit` |
| mypy or pyright config | PostToolUse: type check |
| Jest, vitest or pytest plus a tests directory | PostToolUse: run related tests |
| `.env*`, credentials files, `.git/` | PreToolUse: block Edit/Write to these paths |
| Lock files (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `Cargo.lock`, `poetry.lock`) | PreToolUse: block direct edits |
| Multitasking workflow | Notification hooks (permission_prompt, idle_prompt) |

Notification matchers: `permission_prompt`, `idle_prompt` (60+ s idle), `auth_success`, `elicitation_dialog`.

Example (desktop notification when input is needed; adjust the command for the platform):
```json
{"hooks": {"Notification": [{"matcher": "idle_prompt", "hooks": [{"type": "command", "command": "echo 'Claude is waiting'"}]}]}}
```

Placement: `.claude/settings.json` (project) or a plugin's `hooks/hooks.json`. Hooks must fail open, finish quickly and never reach the network.
