# Ledger schema and writer contract

Data dir: `--dir`, else `$SPEND_DIR`, else `~/.claude/spend` (created with mode 0700; files 0600).

| File | Written by | Purpose |
|---|---|---|
| `ledger.jsonl` | logging hook, `spend.mjs add/void/sync-sessions/budget set` | append-only rows, one JSON object per line |
| `config.json` | `spend.mjs budget set --yes` only | cap, thresholds, scope switch, alert settings, measured sources |
| `prices.json` | the user, by hand | optional dated token prices; never shipped with real numbers |

## Rules

1. **Append only.** No row is ever edited or deleted. Corrections are new rows: a `status` row voids or refunds a charge; a later `session` snapshot supersedes an earlier one.
2. **Session rows are cumulative snapshots.** The latest row per `session_id` (by `ts`, later line wins ties) is the session's amount. Summing a session's rows multiplies its cost by the number of snapshots.
3. **Every amount carries a basis.** No basis means it is shown as Estimated, never Measured. An unknown amount is `null`, never `0`.
4. **A zero cost with nonzero tokens is treated as unknown** (a broken writer), not as free.
5. A torn last line (no trailing newline) is repaired by starting the next append on a new line; malformed lines are counted and reported, never silently dropped from the count.

## Row kinds

### `session` (LLM session snapshot)

```json
{"kind":"session","ts":"2026-10-19T12:00:00Z","session_id":"abc123","source":"hook",
 "model":"<dominant model id>",
 "by_model":{"<model id>":{"input":0,"output":0,"cache_write_5m":0,"cache_write_1h":0,"cache_read":0}},
 "tokens":{"input":0,"output":0,"cache_write_5m":0,"cache_write_1h":0,"cache_read":0},
 "cost_usd":0.42,"cost_basis":"harness","price_as_of":null,"unpriced_models":[]}
```

- `cost_basis`: `harness` (cost the harness itself reported for the session), `table` (priced from `prices.json`, record `price_as_of`), `measured` (provider-reported), or `null` with `cost_usd: null` when nothing could price it.
- `source`: `hook` (logging hook), `sync` (`sync-sessions` backfill), `cli`. `sync-sessions` never writes over a session that already has a non-sync row.
- `by_model` is preferred over a single `model`: a mixed-model session priced at its last model is wrong.
- Token counts must already be de-duplicated per API response (entries sharing a `requestId`/`message.id` repeat the same usage; count each response once, max of each field) and per entry `uuid` across resumed transcripts. Include subagent transcripts (`<session>/subagents/*.jsonl`).

### `api` (paid API or service charge)

```json
{"kind":"api","ts":"2026-10-19T09:00:00Z","id":"api-20261019090000-1a2b3c","provider":"acme-images","tool":"generate",
 "amount_usd":0.04,"cost_basis":"estimated","units":1,"unit_name":"images","session_id":"abc123","note":"","source":"hook"}
```

- `amount_usd: null` records a call whose cost is unknown (shown as Unavailable, listed by name).
- `cost_basis`: `measured` (provider-reported), `manual` (entered from an invoice or receipt; shown as Measured), `estimated` (price list x units, or a quote shown before the call), `extrapolated`.
- `id` must be unique; `add` refuses duplicates.

### `status` (void or refund)

```json
{"kind":"status","ts":"2026-10-20T10:00:00Z","ref":"api-20261019090000-1a2b3c","status":"void","reason":"duplicate entry"}
```

The latest status per `ref` wins. `void` and `refunded` exclude the charge from totals; the original row stays.

### `config_change`

```json
{"kind":"config_change","ts":"...","from":{"monthly_cap_usd":100,"include_llm_sessions":false,"thresholds":{}},"to":{"monthly_cap_usd":150,"include_llm_sessions":false,"thresholds":{}}}
```

Written by `budget set --yes`; an audit trail of cap and policy changes. Ignored by totals.

## Accepted legacy fields (read side only)

Rows without `kind` are inferred: a `session_id` makes it a session snapshot; `provider`, `tool` or `amount_usd` makes it an API row. Aliases read: `timestamp` / `captured_at` for `ts`; `estimated_cost_usd` / `total_cost_usd` for `cost_usd`; `input_tokens`, `output_tokens`, `cache_write_tokens` (treated as 5-minute writes), `cache_read_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens` for token fields; `byModel` for `by_model`; `basis` for `cost_basis`. New writers should emit the canonical form above.

## Contract for a logging or gate hook

- Append rows with a single write per line, `O_APPEND`, mode 0600; never rewrite the file; never block session shutdown on a logging error.
- Before a paid call, run `node <skill-dir>/scripts/spend.mjs check --json [--plus <estimate>]`:
  - exit `0`: allowed; show `level` when it is `WARNING` or `CRITICAL`.
  - exit `1`: cap reached, or `--plus` would reach it (`pending.level_after == "HARD_STOP"`): deny with the JSON's numbers as the reason.
  - exit `2` (`no_config`, `invalid_config`, `no_ledger`, `usage`, `internal`): the state is unknown; ask the user, do not allow silently.
- `lower_bound: true` means some rows in the cap scope are Unavailable or partly unpriced: the real figure is higher than `counted_usd`.

## Legacy budget file (`--legacy-file`)

When the profile sets `budget.legacy_file`, that file is the single budget source and `check` and `add` take `--legacy-file <path>` instead of the data dir. Shape: `{monthly_cap_usd, alert_thresholds: [warn, stop], entries: [{period: "YYYY-MM", amount_usd, date, category, item, source}]}`, the same file the guards-ops budget gate reads. `check` sums this month's entries (same JSON fields and exit codes as above, plus `source: "legacy"`); `add` appends one entry (date in the file's `display_date_format`, `source` estimate or manual) and refuses an `unavailable` amount. A missing or malformed file, a non-numeric amount of this month or a missing cap is exit `2`: unknown, never zero.
