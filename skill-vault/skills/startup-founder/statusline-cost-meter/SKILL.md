---
name: statusline-cost-meter
description: "Set up a custom status line showing context usage, session cost, 5h and 7d plan limits, optional cache countdown, monthly budget percent and git branch. Durum satırı kurulumu, plan limiti, bütçe yüzdesi. Not for spend reports."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Statusline Cost Meter

Install a one-line status line under the prompt that shows context used, the session's cost, subscription window usage (5 hour and 7 day, when the harness reports it), the month's spend against the cap from the local spend ledger, and the git branch, computed from local data in well under 200 ms. Optional segments: prompt cache countdown and turns until the context fills.

```
ctx 42% | $0.4213 | 5h 37% (resets 14:30) | 7d 12% | budget 37% of $250 | git:main
```

Paths below (`scripts/...`, `references/...`) are relative to the directory that contains this SKILL.md; run the scripts with that directory as prefix, for example `python3 <this directory>/scripts/selftest.py`.

## When to use

- The user wants a status line, status bar or prompt footer with context usage, session cost, budget percent or branch.
- The user wants to see how much of the 5 hour or 7 day plan window is used and when it resets.
- The user wants a warning before a prompt cache lapses on a large context, or a rough count of turns until the context fills.
- The user wants to see spend against the monthly cap while working, not only in after-the-fact reports.
- An existing status line is slow, calls the network, or sums cumulative cost rows and shows inflated totals.

## When not to use

- Spend reports, forecasts, CSV export, anomaly checks or setting the cap: spend-budget-tracker.
- Where tokens went in past sessions (cache hits, expensive prompts): session-token-usage-report.
- Blocking paid calls at the cap: the spend logger hook in the guards package; a status line only displays.
- Rewriting subagent rows in the task display: that is `subagentStatusLine`, a different key.

## Requirements

- `python3` 3.8 or newer, standard library only. No `jq`, no `node`, no network, no subprocess per render.
- Optional, for the budget segment: a spend data folder (`$SPEND_DIR`, default `~/.claude/spend`) with `config.json` (`monthly_cap_usd`) and `ledger.jsonl`. spend-budget-tracker creates the config (`budget set`) and accepts manual rows (`add`). The spend logger hook in the guards package fills session rows automatically; without it the ledger holds only rows added by hand. Without a config the segment is hidden; with a config but no ledger it shows `budget n/a`.
- No paid service.

## Steps

1. **Check that a status line can run here.** It is silently off when managed settings set `disableAllHooks`, when the folder is not trusted, and it is narrowed to managed settings under `allowManagedHooksOnly`, `disableAllHooks: true` in user settings, or `--safe-mode`. If any applies, tell the user and stop.

2. **Find existing status lines.** Read the `statusLine` key in `~/.claude/settings.json`, `.claude/settings.json` and `.claude/settings.local.json` of the current project. Project and local values override the user value. If one exists, show it and ask whether to replace it, keep it, or merge its segments by hand.

3. **Pick the scope.** Default: user settings (`~/.claude/settings.json`), so it shows in every project. A plugin cannot ship this: plugin `settings` apply only `agent` and `subagentStatusLine`, and `${CLAUDE_PLUGIN_ROOT}` is not expanded in user settings. The installer therefore copies the script to a stable folder (`~/.claude/statusline/`).

4. **Check the budget source.** Look for `config.json` and `ledger.jsonl` in the spend folder. Decide with the user:
   - cap from `config.json`, or `--cap <usd>` on the command;
   - whether LLM session cost counts toward the cap (`include_llm_sessions` in the config; on subscription plans the harness cost is an API-equivalent estimate, not a bill);
   - `--bridge` only if a spend logger hook reads the harness cost file ([references/ledger-and-bridge.md](references/ledger-and-bridge.md)).

5. **Try the meter on sample input.**
   ```bash
   python3 scripts/statusline-cost-meter.py --explain < scripts/sample-input.json
   ```
   stdout is the line; stderr shows the numbers (context percent, counted USD, utilization, level, lower bound, elapsed ms). Add the options chosen in step 4. Ask whether the user also wants `--cache` (countdown to cache expiry) and `--forecast` (turns to a context target); both are off by default and need the status JSON's `transcript_path` and `session_id`. The sample input has no `rate_limits`, so the limit segments only appear with a real status payload or a copy of the sample that adds them ([references/limits-and-cache.md](references/limits-and-cache.md)).

6. **Show the plan and get approval.**
   ```bash
   python3 scripts/install-statusline.py --dry-run --refresh 30 -- --cap 250
   ```
   It prints the target file, the current and new `statusLine` values, and where the script will be copied. Show this to the user and wait for an explicit yes. Exit code 3 means a different status line exists: rerun with `--force` only if the user chose to replace it.

7. **Install.** Run the same command without `--dry-run`. It copies the script, writes only the `statusLine` key (other keys untouched, symlinked settings edited in place), keeps `settings.json.bak-statusline-<timestamp>`, and prints the revert command. Report both to the user.

8. **Confirm in the session.** The line appears on the next render (after a message, or within `refreshInterval` seconds when idle). `ctx --` until the first response and right after `/compact` is expected.

### Meter options

| Option | Effect |
|---|---|
| `--dir DIR` | Spend data folder (default `$SPEND_DIR`, else `~/.claude/spend`) |
| `--cap USD` | Monthly cap override |
| `--bridge` | Write the harness session cost for a spend logger hook |
| `--show-model` | Prefix `[Model]` |
| `--hide LIST` | Leave out segments: `ctx`, `cost`, `limits`, `budget`, `git` (comma-separated) |
| `--cache` | Add the prompt cache countdown (transcript tail, local only) |
| `--cache-ttl T` | `auto` (default), `5m` or `1h`; `auto` follows env variables and plan, unverified against the current docs |
| `--forecast` | Add `~N turns to 90%` from recent context growth |
| `--compact-at N` | Forecast target percent (default 90) |
| `--plain` | No colors (also `NO_COLOR`) |
| `--cache-dir DIR` | Incremental ledger cache location |
| `--explain` | Numbers as JSON on stderr |

`refreshInterval` (installer `--refresh N`, minimum 1) re-renders while idle, so spend logged by other sessions shows up without typing. Remove with `python3 scripts/install-statusline.py --uninstall` (dry-run first).

## Verification

- `python3 scripts/selftest.py` passes all cases: fallback on bad input, plan limits shown, hidden and malformed, cache countdown and expiry, context forecast, hidden or `n/a` budget, cumulative session rows, void rows, month filter, live session, lower bound, hard stop, cap override, bridge, branch and worktree, installer merge, refusal and uninstall, warm render under 200 ms.
- The installed command runs on its own: `python3 ~/.claude/statusline/statusline-cost-meter.py --explain < <this directory>/scripts/sample-input.json`, with `elapsed_ms` far below 200.
- `python3 -m json.tool ~/.claude/settings.json` succeeds and the other keys are unchanged against the backup (`diff` the two files).
- With a ledger present, `counted_usd` from `--explain` (run without live cost, for example `echo '{}' |`) equals `counted_usd` from the spend tracker's `check --json` for the same folder, unless rows need a price table (then the meter shows a lower bound).

## Pitfalls

- **Summing cumulative rows.** Session rows are snapshots; take the latest per session. Summing them inflates spend several times over.
- **Unknown shown as zero.** No ledger means spend is unknown; the meter shows `n/a`, and rows without amounts make the percent a lower bound (`>=`), never a silent zero.
- **Showing absent limits as zero.** `rate_limits` is missing on API keys, the free plan and before the first response; the segments are then hidden. Never fill the gap by calling a usage API or reading the credentials store.
- **Trusting the cache TTL blindly.** `--cache-ttl auto` infers the lifetime; managed settings or a changed default make it wrong. Pin `--cache-ttl`, or check `usage.cache_creation` (details in the reference). The countdown reads slightly long because transcript timestamps are written after the request starts.
- **Treating harness cost as a bill.** `cost.total_cost_usd` is a client-side estimate per process; a resumed session starts a new count, on subscription plans it is not money charged, and with a managed `modelPricing` it reflects contracted rather than list rates.
- **Slow renders.** No network, no `git` subprocess, no `node` start per render; the ledger is read incrementally (4 MiB per render at most). Anything slower delays the prompt.
- **Overwriting a status line.** Never replace an existing `statusLine` without showing it and asking; the installer refuses without `--force`.
- **Plugin-path commands.** Pointing settings at a plugin cache path breaks on the next plugin update; use the copied script.
- **Month edges.** Months follow local time, as in the spend tracker; a session spanning midnight on the 1st counts in the month of its latest row.
- **Screen sharing.** The line shows spend and branch names; add `--hide cost,budget` (or `git`) where that is sensitive.

## References

- [references/limits-and-cache.md](references/limits-and-cache.md): plan limit segments, cache countdown, TTL resolution and its verification status, context forecast.
- [references/ledger-and-bridge.md](references/ledger-and-bridge.md): files read, ledger row rules, budget math, colors, cache behavior and the bridge file format.
