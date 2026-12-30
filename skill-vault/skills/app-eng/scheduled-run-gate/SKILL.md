---
name: scheduled-run-gate
description: "Deterministic pre-gate for every scheduled or headless run, before any context is read: PAUSED switch, local time window, once per period, atomic lease with expiry, skip record, progress receipt. TR: zamanlanmış görev ön kapısı, periyotta bir kez, duraklat."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Scheduled run gate

Put one cheap, deterministic script in front of every scheduled run so a fire that should not work (paused, wrong day, outside its window, already done this period, another copy running) stops in well under a second, writes its own skip record, and never costs a full read of instructions, rules and reports. On a real run it hands out an atomic claim that the run closes at the end, so a late, duplicated or catch-up fire is harmless.

## When to use

- A job runs from a scheduler (desktop scheduled task, launchd, cron, CI schedule, a headless CLI wrapper) and may fire late, twice, or after sleep.
- You want one switch that stops every scheduled job at once without unregistering anything.
- A run can die halfway and you need the next fire to resume with the unused budget instead of starting over or double-acting.
- You need an honest run log: skips, failures and finished runs as one line each, with no secrets or personal data.

## When not to use

- Designing whether the loop should exist, its goal and its stop rules: `agent-loop-design` first, then put this gate in front of it.
- Gating a side-effecting action (send, publish, spend): `staged-action-queue`. This gate decides whether a run starts, not what it may do.
- An in-session poll or `/loop`: the session already serializes it; a period key adds nothing.
- Validating a cron expression: `cron-expression-check`.

## How it works

| Check, in order | Reads | Verdict when it fails |
|---|---|---|
| 1. Pause switch | `<root>/PAUSED` (empty file, `*`, `all` or any line that is not one id: all; one id per line, case and `# comment` ignored: only those) | `skipped-paused` |
| 2. Schedule row | `<root>/schedule.json` row for the id | `failed` (missing or invalid row) |
| 3. Day and local window | row `days`, `window` | `skipped-out-of-window` |
| 4. Once per period and lease | `<root>/leases/<id>.json` | `skipped-already-ran` (completed, active claim, budget used up) or `failed` (unreadable lease, orphaned lock) |

On `run` the gate claims the period atomically (exclusive lock file plus write-then-rename) and prints a token, whether this is a resume, and the remaining budget. The run calls `finish` with that token at the end. A partial run resumes in the same period with only the unused budget; a claim that expired without `finish` is treated as having spent the whole budget, so unfinished work waits for the next period instead of re-running blind. Rules, formats and edge cases: [references/schedule-and-leases.md](references/schedule-and-leases.md).

The gate never decides what the run does and never grants authority. It is fail-closed toward work: any doubt (bad row, bad lease, orphaned lock, an unreadable `PAUSED` line, a lease folder it cannot write) means no run and a `failed` record that someone will see.

## Steps

1. **Pick a root** the scheduled process can write and that is not synced or shared, for example `~/.claude/ops/run-gate`. Set it with `--root` or `RUN_GATE_ROOT`. Keep `schedule.json` and `PAUSED` human-owned: the automation profile must not be able to edit them (deny rule), only the gate's own `leases/`, `progress/` and `runlog.jsonl`.
2. **Write `schedule.json`** from [assets/schedule.example.json](assets/schedule.example.json): one row per routine with `days`, `window` (local `HH:MM` pair, no midnight crossing), `key` (`day`, `week` or `month`) and `budget_min`. Validate: `python3 scripts/run_gate.py --root <root> check` (exit 0).
3. **Inspect before wiring**: `python3 scripts/run_gate.py --root <root> gate <id> --now 2026-03-05T08:00 --no-record --json` for a time inside and outside each window. Inspection never claims and never writes.
4. **Wire it as step 0** of the scheduled prompt or wrapper, before anything else is read. Exit `0` means work; `10` and `11` mean stop now (the record is already written). Prompt and wrapper templates for desktop scheduled tasks and headless runs: [references/ops-runner-wiring.md](references/ops-runner-wiring.md). To start from the user's profile instead of by hand, `python3 scripts/render_unattended.py settings | task <name> | runner-md` renders the unattended settings overlay, one desktop task prompt (path A headless CLI, path B in-session fallback) and the runner folder's instruction file from `ops_runner.*`; it prints and writes nothing, and installing the result is persistent configuration that needs the user's approval. The overlay pins `MASTER_GUARD_PROFILE=strict` whatever the interactive `guard.mode` is: strict only adds asks and an unattended run turns asks into denies, so the pin only narrows, and the audit log reads only this env to block hook-disabling config changes. z2o-outreach-growth is always a publishing route (the backup when the cloud scheduler is missing, does not list the account or fails), so for every profile, including the default `publishing.social_dir` (null), it also denies every `social_queue.py` verb the guard denies (human-only, attended-only, `serve`, `work` and each subcommand outside the agent table such as `probe`, `refresh`, `oauth-begin`, `render`, `connect`), a real `tick`, the z2o-outreach-growth keychain, approval key and LaunchAgent, and allows only the read-only verbs as exact rules anchored to the installed runtime (`/usr/bin/python3 -I /usr/local/libexec/z2o-outreach-growth/social_queue.py status --json`, `status --calendar`, `check <item>`, `doctor --readonly`), never with a leading wildcard.
5. **Finish every claimed run**: `python3 scripts/run_gate.py --root <root> finish <id> --token <token> --status completed` (or `partial` when budget or a missing capability stopped it; `partial` is designed behaviour, not an error). Name real outputs with `--output`.
6. **Write a progress receipt** when the run was expected to deliver something: `python3 scripts/progress_receipt.py record --file <in.json> --base <artifact base>`. A run record says it ran; a receipt says what became usable and whether that was verified, separately from the business result. Model and template: `agent-loop-design`, [progress receipts](../../orkestrasyon/agent-loop-design/references/progress-receipt.md).
7. **Report health, not just runs**: a daily or weekly summary reads `runlog.jsonl` (execution health) and `progress_receipt.py health --routine <id>` (delivery health: `on-track`, `at-risk`, `stalled`, `unknown`). Missing receipts are `unknown`, never green. Brief format: `agent-loop-design`, [brief template](../../orkestrasyon/agent-loop-design/references/brief-template.md).
8. **Launcher fallback**: the headless wrapper closes every claim it opened. A non-zero agent exit becomes `finish --status partial --notes "agent exit <n>"`, so the next fire in the same period resumes with only the unused budget (the cause may be transient). Only when `finish` itself is refused, or the runner cannot start, does it append `record <id> --status failed`. A desktop task that dies mid-run leaves its claim open until the deadline; the period then counts as spent and the next fire records `skipped-already-ran` with `period budget used up`. No crash is silent.
9. **Self-repair stays a candidate**: a run that finds a defect in its own instructions writes a candidate with the full current text as its undo and never edits the instruction itself. Format: [references/self-repair-candidates.md](references/self-repair-candidates.md).

## Verification

- `python3 scripts/run_gate.py --root <root> check` exits 0.
- For every routine: an inspection inside its window prints `run`, one outside prints `skipped-out-of-window`; with an empty `PAUSED` file every routine prints `skipped-paused`.
- Two back-to-back real `gate` calls in the same window: the first exits 0 with a token, the second exits 10 with `another claim is active`.
- After `finish ... --status completed`, `status <id>` shows the lease `completed` and the last record `ok`; a further fire in the same period exits 10.
- `runlog.jsonl` has exactly one line per skip, failure and finished run, and no line carries a secret, an email address or more than one line of text (the gate refuses those with exit 3). A refused `finish` leaves the claim `in-progress`, so it can be retried with clean notes.
- Tests: `python3 -m unittest tests.test_run_gate tests.test_progress_receipt` from the repository root.

## Pitfalls

- Reading the instructions, contract or reports before the gate: the whole point is that a skip costs nothing.
- A weekly routine on Sunday: the ISO week ends on Sunday, so it shares a period with the Monday to Saturday before it and one of the runs is lost silently (`check` refuses it).
- Windows across midnight: split the routine; the period key would otherwise jump mid-window.
- Deleting a `.lock` file while a run may still own it. An orphaned lock is reported as `failed` after two minutes; confirm no run is alive, then remove it by hand.
- Treating `skipped-*` as failures in a dashboard, or counting them as productive runs. They are neither.
- Letting the automation write `PAUSED` or `schedule.json`. A job that can clear its own pause cannot be stopped.
- Catching up by flushing old outbound items. A resumed run revalidates dates, approvals and external receipts first; it never sends what was due last period.
- Expecting the gate to stop a desktop scheduled task without any model turn: the prompt still starts a session. For a zero-model skip use the headless wrapper, which runs the gate before the agent CLI starts.

## Requirements

`python3` 3.8 or newer, standard library only. No network, no install. Scripts run the same on macOS and Linux.

## References

- [references/schedule-and-leases.md](references/schedule-and-leases.md): schedule format, day tokens, period keys, lease states, verdicts, exit codes, run record.
- [references/ops-runner-wiring.md](references/ops-runner-wiring.md): scheduled task prompt, headless wrapper, catch-up behaviour, kill switch.
- [references/self-repair-candidates.md](references/self-repair-candidates.md): defect in own instructions turned into a reviewable candidate.
- `scripts/run_gate.py`: `gate`, `finish`, `record`, `status`, `check`.
- `scripts/progress_receipt.py`: `validate`, `record`, `health`.
- `scripts/render_unattended.py`: `settings`, `task <name>`, `runner-md` from the profile; templates [assets/unattended-settings.template.json](assets/unattended-settings.template.json), [assets/desktop-task.template.md](assets/desktop-task.template.md), [assets/runner-claude-md.template.md](assets/runner-claude-md.template.md).
- [NOTICE.md](NOTICE.md): origin and changes.
