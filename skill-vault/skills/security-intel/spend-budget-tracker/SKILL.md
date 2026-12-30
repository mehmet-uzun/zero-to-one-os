---
name: spend-budget-tracker
description: "Report agent and paid API spend from the local append-only ledger: budget status vs monthly cap, burn rate, forecast, spikes, outlier sessions, CSV export, manual entry. Harcama raporu, bütçe durumu, aylık tavan. Not token breakdown or setup audit."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Spend budget tracker

Answer "how much have we spent, are we inside the monthly cap, and is spend accelerating?" from one local, append-only ledger, with one script. Every amount is labeled Measured, Estimated, Extrapolated or Unavailable, and an unknown amount is never shown as $0.

## When to use

- "How much did I spend this month / today?", "are we over budget?", "what will the month end at?", "is spend spiking?", "which session was abnormally expensive?", "export spend as CSV".
- Recording a paid API or service charge by hand (an invoice, a credit top-up, a call the logging hook missed).
- Setting or changing the monthly cap and alert thresholds (with the user's explicit confirmation).
- Gating a paid call from a script or hook: `check --json --plus <estimate>`.

## When not to use

- Where tokens went (cache hit rate, expensive prompts, subagent fan-out): use `session-token-usage-report`; it counts tokens, not dollars.
- What was shipped for that spend: use `work-impact-receipts`.
- Static audit of the setup for token leaks: use `context-bloat-auditor`.
- Automatic per-call logging and blocking: that is the job of a logging and gate hook (`spend-logger-budget-gate` in the guards package). This skill reads and maintains the same ledger and works without it.

## Requirements

- `node` 18 or later. Local files only; no network, no package install.
- Data dir: `--dir`, else `$SPEND_DIR`, else `~/.claude/spend` (`config.json`, `ledger.jsonl`, optional `prices.json`). Schema and writer contract: [references/ledger-schema.md](references/ledger-schema.md).
- Optional: `prices.json` (copy [references/prices.example.json](references/prices.example.json), fill it from the provider's current pricing page, set `as_of`). Without it, session rows that carry no cost stay Unavailable.
- Optional, for Measured figures: a provider's own usage or credits CLI, run read-only through `scripts/provider-usage.mjs`. No paid service is needed for anything else.
- `<skill-dir>` is the directory that contains this SKILL.md. Below, `spend` means `node "<skill-dir>/scripts/spend.mjs"`. Turkish aliases work for every subcommand: `rapor`, `kaydet`, `iptal`, `kontrol`, `projeksiyon`, `ivme`, `aykiri`, `saglik`, `butce`, `senkron`, `alarm`.

## Steps

1. **Look before you answer.** Run `spend report` (default period: this calendar month). If it says the ledger is not found, say "nothing has been recorded", never "$0 spent", and go to step 2. Never invent figures from memory or from price lists.

2. **Populate the ledger when nothing writes it.** If the logging hook is not installed:
   - LLM sessions: `spend sync-sessions --since 30d --dry-run`, then without `--dry-run`. It reads local transcripts, de-duplicates per API response and per entry, includes subagents, and writes one cumulative snapshot per session (cost from `prices.json`, else Unavailable). It never overwrites a row the hook wrote.
   - Paid calls: `spend add --amount 0.04 --basis estimated --provider acme-images --tool generate --units 1 --unit-name images`. `--basis` is required (`measured`, `manual` for an invoice amount, `estimated`, `extrapolated`); `--amount unavailable` records a call whose cost is unknown. Read the row back to the user.

3. **Pick the subcommand for the question.**

   | Question | Command | Exit 1 means |
   |---|---|---|
   | Spend for a period, by label, model, provider; today vs yesterday; last 7 days | `spend report --period month` (`today`, `yesterday`, `7d`, `30d`, `prev-month`, `YYYY-MM`, `all`) | - |
   | Are we inside the monthly cap? | `spend check` | HARD_STOP reached |
   | Would this pending call cross the cap? | `spend check --plus 0.50 --json` | the call would reach HARD_STOP |
   | Month-end forecast, days until 75/90/100% | `spend projection --window 7d` | month projected at or above the hard stop |
   | Is spend accelerating? | `spend burn --bucket 1d --lookback 14d --alert-pct 100` | latest bucket above prior mean by more than the threshold |
   | Which session (or call) is an outlier? | `spend anomaly --since 30d` (`--scope api` for calls) | with `--alert-outliers N`, N or more outliers |
   | Everything at once | `spend health` | any alert; exit 2 (config or data error) outranks it |
   | One line in the alerts file (scheduled job) | `spend alert --file <alerts file>` (warning once a month, hard stop once a day) | HARD_STOP reached; exit 2 when the cap is unknown, nothing written |
   | Spreadsheet | `spend csv --period month --out spend-YYYY-MM.csv` | - |

   Add `--json` for machine-readable output. Methods, thresholds and edge cases: [references/methods.md](references/methods.md).

4. **Present the answer honestly.**
   - Quote each amount with its label ("$12.40 Measured + $3.10 Estimated"). Sub-dollar amounts with four decimals, larger with two.
   - If the output says LOWER BOUND, say the real figure is higher and name the Unavailable models or providers it lists.
   - LLM session estimates count toward the cap only when `include_llm_sessions` is true. On a flat-rate subscription they are not a bill: show them separately and say so.
   - Projections assume the current rate holds; say that in one clause.
   - Flag a STALE price file and any malformed or unusable ledger lines the output reports.

5. **Set or change the cap only on the user's request.**

   ```bash
   spend budget set --cap 100 --include-llm-sessions no          # dry run: prints current and proposed config
   spend budget set --cap 100 --include-llm-sessions no --yes    # only after an explicit yes to that exact config
   ```

   Show the full proposed config before writing. When the change raises the cap, especially right after a paid call was blocked, make sure the user knows why spend reached the cap first; that friction is the point. Every change is logged as a `config_change` row. Thresholds: `--thresholds 0.5,0.75,0.9,1`.

6. **Correct, never delete.** `spend void <id> --reason "duplicate"` (or `--status refunded`) appends a status row; the original stays. For a filtered void (`--provider`, `--tool`, `--period`, `--basis`), run it once without `--yes`, show the list, and add `--yes` only after the user agrees.

7. **Optional: reconcile with a Measured figure.** With the user's agreement, add a read-only source to `config.json` under `measured_sources` (see [references/config.example.json](references/config.example.json)), then:

   ```bash
   node "<skill-dir>/scripts/provider-usage.mjs" run acme
   ```

   It runs the configured argv without a shell, refuses write or auth verbs, caps each stream at 1 MiB, kills the process group on timeout, and redacts secrets and identities. Compare its figure with `spend report --json` for that provider and period. If the user wants the measured figure to replace the estimates, void the estimated rows (filtered void, step 6) and add one `--basis measured` row; never keep both, or the period is counted twice.

## Verification

- Script health, offline and without touching the real ledger: `node "<skill-dir>/scripts/selftest.mjs"` prints `all passed` and exits 0.
- The subcommand you relied on exited 0 (or 1 for an alert you are reporting); exit 2 is never reported as a result, only as "configuration or data problem" with its message.
- Every figure in the answer appears in the command output, with the same label.
- After `add`, `void` or `budget set --yes`: `spend report --json` (or `budget show`) reflects the change, and `wc -l` on the ledger grew by the rows written.
- Gate check: `spend check --json; echo $?` gives exit 1 exactly when `level` (or `pending.level_after`) is `HARD_STOP`.

## Pitfalls

- **Summing cumulative rows.** Session rows are running totals; the script takes the latest row per session. Adding rows by hand multiplies the cost by the number of snapshots.
- **Unknown is not zero.** A missing ledger, a null amount, an unpriced model or a zero cost with nonzero tokens is Unavailable. Never write `$0` for it.
- **Hard-coded prices go stale silently.** The script has no price table; only a dated `prices.json` or a harness-reported cost turns tokens into dollars. Do not paste prices into the answer from memory.
- **Measured vs estimated double count.** A provider's measured total and the per-call estimates for the same period describe the same money; keep one (step 7).
- **Session dating.** A session is dated by its latest snapshot, so a session that runs across midnight or a month boundary lands entirely in the later period.
- **Local time.** Days and months are the machine's local calendar; say so if the user's billing period is UTC.
- **Secrets in argv.** Never put a key or token in a `measured_sources` argv; the provider CLI should read its own credential store.
- **Raising a cap to get past a block** without the user's explicit confirmation of the full new config defeats the tool.

## References

- [references/ledger-schema.md](references/ledger-schema.md): files, row kinds, accepted legacy fields, contract for a logging or gate hook (`check --json` exit codes).
- [references/methods.md](references/methods.md): labels, cap scope, ladder, projection, burn, MAD outliers, health, price rules.
- [references/config.example.json](references/config.example.json), [references/prices.example.json](references/prices.example.json): templates.
- `scripts/spend.mjs`: the ledger tool (`spend help` lists every flag).
- `scripts/provider-usage.mjs`: optional read-only bridge to a provider usage CLI.
- `scripts/selftest.mjs`: offline self-test (temp data dir, fixed clock).
