# spend-logger-budget-gate

Hook that keeps the spend ledger filled and gates paid calls against the monthly cap. Reads and writes the same files as the `spend-budget-tracker` skill, so reports, projections and the status line see its rows.

## What it does

| Event | Behaviour |
|---|---|
| Stop (async) | Appends one cumulative session snapshot (de-duplicated per API response, subagents included, per-model split). Cost: fresh harness figure, else dated `prices.json`, else unknown (`null`, never 0). Skips when tokens did not change. |
| PreToolUse | Only for calls listed in `gate.json`. Runs `spend.mjs check --json --plus <estimate>`: cap reached or would be reached -> deny; state unknown (no config or ledger, tool missing, any error) -> ask; CRITICAL -> ask; WARNING -> allow with a visible warning; listed expensive skill -> ask with the estimate. |
| PostToolUse | Listed call with a known estimate -> one `api` row (estimated). No estimate -> nothing written, the model is told to record the real amount. |

Bash and WebFetch calls are gated the same way when a URL in them (an argument of an HTTP client such as `curl` or `wget`, or the WebFetch url; mentions in `grep`, `git` or `echo` lines do not count) names a host from `paid_hosts` and matches none of `free_patterns` (free reference endpoints). A shell line is checked one command at a time (split on `&&`, `||`, `;`, `|`, newlines), so `ls && curl <paid url>` is still caught; a line that names no paid host exits early.

Unlisted tools are free by definition and are never touched. The hook never creates the ledger.

### Run mode, legacy budget file, audit log

- **Unattended and subagent runs:** every `ask` becomes `deny`, because nobody can confirm it. A run is unattended when `MASTER_GUARD_UNATTENDED=1`, `CLAUDE_OPS_PROFILE=unattended` or the permission mode is `dontAsk`; a subagent is a call with `agent_id` (set `MASTER_GUARD_SUBAGENT_ASK=ask` to keep asking there). `bypassPermissions` counts as interactive. Interactive sessions still ask. Cap `deny` and WARNING are the same in every mode.
- **`budget.legacy_file`:** when the profile sets it, that file (`{monthly_cap_usd, alert_thresholds, entries[{period, amount_usd}]}`) replaces `spend.mjs` as the budget source: this month's entries plus the estimate give HARD_STOP at `budget.stop_pct` (100) and WARNING at `alert_thresholds[0]` (else `budget.warn_pct`, 80). The parser is fail-closed: a missing, unreadable or capless file, `entries` that is not a list of objects, or a this-month amount, cap or threshold that is not a finite number is state unknown (`ask`), never 0 spent. The session brief (`session-lifecycle-hooks.py`) reads the file through the same parser and shows `BUDGET UNKNOWN` in that case.
- **Audit log:** each `ask` and `deny` is appended to `tamper-evident-audit-log.py` beside the script when it is installed (kind, provider, level; no call content), best effort, so repeated denies feed its circuit breaker. Allow and WARNING are not logged.

## Requirements

- `python3` (standard library) and `node` 18+ (the gate calls `spend.mjs`; no network, no paid service).
- The `spend-budget-tracker` skill from the core package (auto-located next to this package, or set `SPEND_TOOL` or `spend_tool`).

## Setup

1. Initialise cap and ledger once (dry run first, add `--yes` after reading the config it prints):
   `node <spend-budget-tracker>/scripts/spend.mjs budget set --cap 100 --include-llm-sessions no --yes`
   Keep `include_llm_sessions` false on a flat-rate subscription; true with pay-per-token keys.
2. Copy `gate.example.json` to `~/.claude/spend/gate.json` (or `$SPEND_DIR/gate.json`) and list your paid tools and expensive skills. `tool` is a regex searched in the tool name, `skill` must match the whole skill name, `estimate_usd` is per unit. `paid_hosts` maps a host (subdomains included) to a provider name or to `{"provider", "estimate_usd"}`; `free_patterns` are regexes searched in the URL. Neither has a default: no `paid_hosts` means no curl or WebFetch gating, no `free_patterns` means every call to a listed host is paid. A URL built from a shell variable (`curl "$BASE/..."`) is not seen.
3. Optional: `prices.json` for token pricing (see the tracker's `references/prices.example.json`), and a status line bridge (`statusline-cost-meter --bridge`) so Stop records the harness's own session cost.
4. Marked tool descriptions: if your MCP tools carry a cost marker in their description, `python3 scripts/spend-logger-budget-gate.py suggest tools.json` turns a `[{"name","description"}]` list into `paid_tools` entries (default marker `COST WARNING`, change with `--marker`). Tools without the marker count as free.

## Verify

```bash
python3 scripts/spend-logger-budget-gate.py --self-test        # offline, temp dir, ends with: all passed
echo '{"hook_event_name":"PreToolUse","tool_name":"mcp__acme-images__generate","tool_input":{"num_images":2}}' \
  | SPEND_DIR=<dir> python3 scripts/spend-logger-budget-gate.py   # silent when under the cap, JSON decision otherwise
```

## Notes

- Fail-open for bugs in the hook itself (bad stdin, internal exception: exit 0, no output). A paid call whose budget state cannot be read gets `ask`, not silent allow.
- A broken `gate.json` shows a visible `systemMessage` instead of silently gating nothing.
- Stop reads the full transcript each time; it is async, so it never delays a turn. Disable everything with `MASTER_SPEND_GATE_OFF=1`.
- Raising the cap is the user's decision, made through `budget set --yes`, never through this hook.
