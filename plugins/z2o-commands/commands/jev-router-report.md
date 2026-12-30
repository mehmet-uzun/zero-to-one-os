---
description: Jev router report: Jev engine vs local router adoption from route-events, inject vs control arm, paired rank comparison, engine latency and cost; legacy shadow analysis only when decisions.jsonl exists
argument-hint: [--days N] [--window 30] [--sample 20] [--seed 0] [--include-subagents] [--route-events PATH] [--out DIR]
disable-model-invocation: true
---

# Jev router report

Arguments: `$ARGUMENTS` (empty means defaults: all days, capped at 365 for the route-events part; 30 minute window, 20 sample rows and seed 0 apply only to the legacy section).

1. Find the script. Glob `~/.claude/plugins/cache/*/z2o-router/*/scripts/report.py`; if absent, glob `**/plugins/jev-router/scripts/report.py` under the zero-to-one-os checkout. Use the newest match's full path.
2. Run `python3 <report.py> $ARGUMENTS`. It reads only local files and sends nothing anywhere:
   - `~/.claude/master-local/router/route-events.jsonl` (or `$AM_ROUTER_EVENTS_DIR/route-events.jsonl`, or `--route-events`): read through z2o-os `route_report.py` (the single reader of route-events), which also reads `~/.claude/projects/*/*.jsonl` transcripts and skips isolated directories from the profile (no isolation configured means no transcript is read).
   - `~/.claude/master-local/jev-router/engine.jsonl`: Jev engine calls, status, reason, API requests, USD, latency.
   - `~/.claude/master-local/jev-router/amcore.jsonl`: current local router suggestion rows (prompt hash only), still written on every prompt by z2o-os `router.py` (`jev_karsilastirma`) while the jev-router flag is on; `route_report.py` uses them as the local suggestion source for turns whose transcript has no router output.
   - `~/.claude/master-local/jev-router/decisions.jsonl`: legacy shadow hook log (stopped 31 Oct 2026); shown only as a separate legacy section with its last row time, joined there with the `amcore.jsonl` row of the same session and prompt hash.
   Exit 1 with "günlük yok" means none of route-events.jsonl, engine.jsonl and decisions.jsonl exists: unmeasured, not zero; check `/toggle status jev-router` and that the z2o-router plugin is enabled. A "yalnız eski decisions.jsonl var" warning means only the legacy log exists: say plainly that current Jev data was not measured.
3. Read `<out>/report.md` (the script prints `out`; default `~/.claude/master-local/jev-router/rapor-GGAAYY/`). Do not paste session ids or prompt text.
4. Reply in Turkish, short:
   - Source line: row counts of route-events, engine.jsonl and decisions.jsonl, and any warning.
   - Jev mode (flag and arm counts), Jev engine and local engine turn adoption, per-suggestion and attributable adoption.
   - Arm adoption and arm difference (inject minus control, with n and the 95% interval; a direction hint only), paired rank comparison (Jev ahead, local ahead, equal).
   - Engine log: rows by command and status, top reasons, API requests, USD, p50/p95 latency.
   - The legacy shadow section only if present, labelled as legacy with its last row time.
   - Paths of `report.html` (single file) and `report.json`.
5. Remind the criteria from the report's "Ölçütler (inject dönemi)" section: the arm difference is only a direction hint (about 186 turns per arm needed); the decision rests on the paired rank comparison; Jev engine adoption not below the local engine, low error and timeout rate, p95 under 3000 ms, monthly cost within the budget cap; a missing log is unmeasured. End with one recommendation: stay in inject, switch to shadow (`/toggle jev-router shadow`) or turn off (`/toggle jev-router off`); do not change the flag yourself.
