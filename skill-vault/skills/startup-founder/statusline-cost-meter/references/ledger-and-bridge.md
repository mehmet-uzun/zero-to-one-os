# Ledger, budget math and the cost bridge

How `scripts/statusline-cost-meter.py` turns local files into the budget segment, and the optional file it writes for a spend logger hook. The rules mirror the spend tracker (`spend-budget-tracker`), so the status line and `spend.mjs check --json` agree.

## Files read

| File | Used for | Missing or broken |
|---|---|---|
| stdin status JSON | `context_window`, `cost.total_cost_usd`, `session_id`, `workspace.current_dir`, `model.display_name` | Line prints `ctx --` |
| `<dir>/config.json` | `monthly_cap_usd` (> 0), `include_llm_sessions` (default false), `thresholds` | No file and no `--cap`: budget segment hidden. Unreadable or invalid: `budget: config?` |
| `<dir>/ledger.jsonl` | Append-only spend rows | `budget n/a` (spend unknown, never shown as 0%) |
| `.git/HEAD` (walks up from `workspace.current_dir`) | Branch, or 7-char sha when detached; `.git` files of linked worktrees are followed | Segment omitted |

`<dir>` is `--dir`, else `$SPEND_DIR`, else `~/.claude/spend`.

## Ledger rows

One JSON object per line. Kind is `kind` when present; otherwise a row with `session_id` is a session row, and a row with `provider`, `tool` or an `amount_usd` key is an api row. Timestamps come from the first parseable of `ts`, `timestamp`, `captured_at`, `capturedAt`, `ended_at`, `endedAt` (ISO 8601; date-only means UTC midnight, date-time without offset means local time).

| Kind | Amount field | How it counts |
|---|---|---|
| `session` | `cost_usd`, else `estimated_cost_usd`, else `total_cost_usd` | Rows are cumulative snapshots: the row with the latest timestamp per `session_id` wins. Never sum rows of one session. Counted only when `include_llm_sessions` is true. Zero cost with non-zero tokens needs a price table, so it is unavailable here |
| `api` | `amount_usd`, else `cost_usd` | Summed. `id` (else `line-<n>`) is what status rows refer to |
| `status` | none | Latest status per `ref`; `void` or `refunded` removes that api row |
| other (`config_change`, unknown) | none | Ignored |

Month: rows whose timestamp falls in the current local calendar month. Thresholds default to info 0.5, warning 0.75, critical 0.9, hard stop 1.0; they must rise and stay within (0, 2].

Live session: when sessions count toward the cap, the current session contributes `max(ledger value, cost.total_cost_usd)`, because the ledger is written at Stop and lags the live figure.

Unknown is not zero: any counted row without a usable amount turns the figure into a lower bound, shown as `>=`. For the exact figure with a dated price table, run the spend tracker's `check`.

## Display

`ctx 42% | $0.4213 | budget 37% of $250 | git:main`

| Segment | Color |
|---|---|
| `ctx N%` | green below 70, yellow from 70, red from 90; `ctx --` when the harness has no figure yet |
| session cost | plain; 4 decimals below $1, else 2 |
| `budget N% of $CAP` | plain below warning, yellow at warning, red at critical, bold red plus `STOP` at hard stop; ` ...` while a large ledger is still being caught up |
| `git:<branch>` | plain |

`--plain` or the `NO_COLOR` environment variable turns colors off. `--show-model` adds `[Model]` in front. `--hide ctx,cost,budget,git` leaves segments out; a hidden budget segment also skips reading the config and ledger.

## Cache

The ledger is append-only, so the script remembers the byte offset it reached and the month state in `~/.cache/statusline-cost-meter/cache-<hash>.json` (mode 600; `--cache-dir` moves it). Each render parses only the new bytes, at most 4 MiB per render, so a very large ledger catches up over a few renders instead of slowing the prompt. The cache is rebuilt when the month changes, the ledger file is replaced (inode) or shrinks. If you edit the ledger by hand without changing its size, move the cache file to the trash.

## Cost bridge (opt-in, `--bridge`)

A Stop hook that records session cost cannot see the harness's own cost figure; the status line can. With `--bridge`, each render writes:

```
<system temp dir>/harness-cost-<session_id>.json
{"ts": <epoch seconds>, "cost_usd": <number>}
```

A spend logger may prefer this value over a transcript estimate when `ts` is fresh, for example within 300 seconds. The file is written atomically, only for session ids matching `[A-Za-z0-9_-]{1,128}`, and only when the harness reported a cost. Without a logger reading it, leave `--bridge` off.
