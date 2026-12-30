# Methods

## Labels

| Label | Source | Notes |
|---|---|---|
| Measured | provider-reported spend (`measured`), or an amount entered from an invoice (`manual`) | the only label that may be called "spent" without qualification |
| Estimated | harness-reported session cost (`harness`), dated local price file (`table`), price list x units (`estimated`), or a legacy row with no basis | always shown with the word Estimated |
| Extrapolated | scaled from a sample (`extrapolated`) | low confidence; say so |
| Unavailable | no amount | listed by name with its token count; never added as $0 |

Totals are broken down by label ("Measured $2.00 + Estimated $0.50"). A total with any Unavailable or partly unpriced row is a lower bound and says so.

## Cap scope

`config.include_llm_sessions` decides whether LLM session estimates count toward the monthly cap. On a flat-rate subscription the per-session figure is not a bill: keep it `false` and the report shows sessions in their own row. With pay-per-token API keys, set it `true`.

## Budget ladder (`check`)

Month = local calendar month. `utilization = counted / monthly_cap_usd`.

| Utilization | Level | Action |
|---|---|---|
| >= hard_stop (default 1.00) | HARD_STOP | stop paid calls; exit 1 |
| >= critical (0.90) | CRITICAL | ask before every paid call; prefer free or local routes |
| >= warning (0.75) | WARNING | show the user; look for cheaper routes |
| >= info (0.50) | INFO | note it |
| below | OK | nothing |

`--plus <usd>` evaluates a pending call: exit 1 if `counted + plus` reaches the hard stop. The exit code is set in both text and `--json` modes; a JSON-only path that forgets the exit code silently disables the gate.

## Projection

- `rate = spend in window / effective days`, where effective days = window, shortened to the ledger's history when the ledger is younger than the window (minimum one day). Without this, a two-day-old ledger divides by seven and understates the rate.
- `projected_month_end = month_to_date + rate x days_left_in_month`.
- For each of warning, critical, hard_stop: `days_until = max(0, cap x threshold - month_to_date) / rate`, ETA date, and whether it lands in this month. `rate = 0` gives "never".
- Horizons 7/30/90/365 days = `rate x days`.
- Alert (exit 1): projected month end >= cap x hard_stop.
- Stationarity: linear extrapolation assumes the current rate holds. Re-run after any workload change.

## Burn (acceleration)

- Buckets of `--bucket` (default 1d) counted back from now over `--lookback` (default 14d); bucket 0 is the newest.
- `delta = latest - mean(prior non-empty buckets)`, `delta_pct = delta / mean`.
- Alert (exit 1) when `delta_pct > alert_pct` (default +100%). Independent of the budget: it catches a runaway loop before the cap does.
- Cold start: no prior non-empty bucket, or prior mean $0: the alert is skipped with a reason, exit 0. `bucket > lookback` is a usage error (exit 2).

## Anomaly (outliers)

- Values: priced session amounts (default) or API call amounts (`--scope api`) within `--since` (default 30d).
- Median and MAD (median absolute deviation); modified z = `0.6745 x (x - median) / MAD` (Iglewicz and Hoaglin); outlier when `|z| > 3.5`.
- Why not mean and standard deviation: one huge session inflates both, and later outliers hide inside the new "normal". Median and MAD ignore up to half the data.
- Edge cases: fewer than 3 values: not computed. MAD = 0 (half the values identical): not computed, explained. Tiny MAD gives huge z; that is correct.
- Direction: `high` = long or runaway session, expensive model, loop; `low` = crash, dropped or unfinished session.

## Health (composite)

Runs budget, burn, anomaly, projection; exit = max. A config or data error (2) outranks an alert (1), so a broken pipeline never looks healthy. Defaults: burn +100%, anomaly >= 1 outlier, projection month end >= hard stop. Set `alert_pct` or `alert_outliers` to 0 in config to disable that leg's alert; `--skip` removes a leg for one run.

## Alert (`alert`)

`spend alert --file <alerts file>` turns the ladder into at most one line in the user's alerts file (profile key `queues.alerts_file`) per period: WARNING or CRITICAL once a calendar month, HARD_STOP once a calendar day while it holds; a stop line in the month also silences the warning. Each line ends with a tag (`[spend-alert 2026-10 warning]`, `[spend-alert 2026-10-14 stop]`), so a rerun, a second scheduler or a retry finds its own line instead of writing a duplicate.

- The line is `- [ ] <stamp> | spend | <label>: <text> <tag>`, the shared alert form documented in `docs/reference/ops-layout.md`. It is written through z2o-os's `scripts/alerts.py` when that script is reachable (the stamp copies the form the file already uses); otherwise the script appends the same form with an ISO 8601 UTC stamp.
- Labels: `--warn-label` (default `WARNING (budget)`, set it to the profile's `approval_gates.notices.budget`) and `--stop-label` (default `STOP`).
- No config or no ledger: exit 2, status `unknown`, nothing written. An unknown cap never produces a silent "ok".
- Exit 0 below the hard stop, 1 at HARD_STOP (written or already present), 2 on a config or data error. `--dry-run` prints the line without writing.
- Matching a percentage ladder from a profile: `budget.warn_pct` 80 and `stop_pct` 100 map to `--thresholds 0.5,0.8,0.9,1` (warning at 0.8, hard stop at 1.0); set them with `budget set --thresholds ... --yes` only after the user confirms.

## Prices

- `prices.json` is the only place a token price lives. Rates are per million tokens for `input`, `output`, `cache_write_5m`, `cache_write_1h`, `cache_read`. Model keys match exactly or by longest prefix.
- A missing rate for a token type that has tokens makes that model unpriced (listed by name), never zero.
- `as_of` is required; older than `price_max_age_days` (default 90) is flagged STALE in every output. Price tables go stale silently, and two copies disagree: keep one.
- A cost the harness reported for a session always beats a table estimate; `sync-sessions` never overwrites a hook row.
