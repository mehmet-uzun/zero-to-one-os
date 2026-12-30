# Wiring the gate into a scheduler

Placeholders: `<GATE>` is the absolute path of `scripts/run_gate.py` (copy it to a stable location outside any plugin cache so updates do not move it), `<RECEIPT>` the same for `progress_receipt.py`, `<ROOT>` the gate root, `<RUNNER>` the working folder of unattended runs, `<ID>` the routine id.

The root must be writable by the scheduled process. In a sandboxed unattended profile, add `<ROOT>` to the sandbox write allowlist and deny the automation edit access to `<ROOT>/schedule.json` and `<ROOT>/PAUSED`.

## 1. Desktop scheduled task (model reads the prompt first)

The session still starts, but the gate runs before any instruction file or report is read, so a skip ends after one short tool call.

```text
Step 0, before reading any other file: run
  python3 <GATE> --root <ROOT> gate <ID> --json
If the exit code is not 0, write one line with the verdict and stop. Read nothing else.
If it is 0, keep claim.token from the output and do the job below.
If claim.resume is true, carry existing progress over, revalidate dates, approvals and external
receipts before continuing, and do not restart completed units.

<the job prompt, for example: produce today's brief as described in CLAUDE.md>

Last step, always: run
  python3 <GATE> --root <ROOT> finish <ID> --token <token> --status completed --output <report path>
Use --status partial when the budget ran out or a capability was missing. If a deliverable was
expected, also write a progress receipt with python3 <RECEIPT> record --file <json> --base <base>.
```

Permission note: the unattended profile must allow `python3 <GATE> *` and `python3 <RECEIPT> *` without a prompt, otherwise the run hangs at step 0 and leaves no record.

Desktop catch-up: a desktop app that was asleep at the fire time typically runs one late catch-up; inside the window it works, outside it skips. Verify this on your version: it could not be checked when this method was written.

## 2. Headless wrapper (zero model cost on a skip)

The gate runs before the agent CLI starts, so a skipped fire costs nothing.

```bash
#!/usr/bin/env bash
# run-<ID>.sh: gate, run the agent, finish. Called by launchd, cron or by hand.
set -u
GATE=<GATE>; ROOT=<ROOT>; ID=<ID>
out=$(python3 "$GATE" --root "$ROOT" gate "$ID" --json); rc=$?
case "$rc" in
  0) ;;
  10) exit 0 ;;                    # skipped: the gate already wrote the record
  11) exit 11 ;;                   # failed: record written; alert on it
  *) python3 "$GATE" --root "$ROOT" record "$ID" --status failed --notes "gate exit $rc" || true
     exit "$rc" ;;                 # any other code: the gate may have written nothing; alert
esac
token=$(printf '%s' "$out" | python3 -c 'import json,sys; print(json.load(sys.stdin)["claim"]["token"])')
cd <RUNNER> || { python3 "$GATE" --root "$ROOT" record "$ID" --status failed --notes "runner folder missing"; exit 1; }
claude -p --permission-mode auto --settings <RUNNER>/<settings overlay> "<job prompt for ID>" < /dev/null
code=$?
if [ "$code" -eq 0 ]; then st=completed; else st=partial; fi
python3 "$GATE" --root "$ROOT" finish "$ID" --token "$token" --status "$st" --notes "agent exit $code" \
  || python3 "$GATE" --root "$ROOT" record "$ID" --status failed --notes "finish refused, agent exit $code"
```

Exit decisions in this wrapper: a non-zero agent exit is `partial` on purpose (the period resumes with the unused budget; a crash that repeats shows up as several `partial` lines for one period). `record --status failed` is only the fallback when `finish` is refused (token mismatch, busy lock, or exit 3 for a refused note); a refused `finish` leaves the claim `in-progress`, it expires at its deadline and the period counts as spent.

Treat exit 11, and any exit other than 0 and 10, as an alert in whatever reads the run log or the launcher status (a `failed` record means a human has to look). Adapt the agent command to the CLI in use and keep its own spend and turn caps.

launchd folds missed fires into one run on wake; cron skips missed fires for good. The window guard makes both safe; only cron loses the run, so give cron jobs a catch-up span in `days`.

## 3. Kill switch

- Stop everything: create an empty `<ROOT>/PAUSED`. Every gated routine skips from its next fire; nothing is unregistered.
- Stop one routine: put its id on a line in `<ROOT>/PAUSED` (case and a trailing `# reason` are ignored). A line that is not one routine id, `*` or `all` stops every routine: when in doubt the switch pauses more, never less.
- Resume: delete the file or the line. No routine ever creates, edits or deletes it.

## 4. Reading health

```bash
python3 <GATE> --root <ROOT> status                     # lease and last record per routine
python3 <RECEIPT> health --routine <ID> --receipts <ROOT>/progress --json
```

A weekly operations report should count, per routine: `ok`, `partial`, `failed`, each skip kind, and the delivery health. A routine with only skips for longer than its period is a scheduling fault (wrong window, wrong day, permanent pause), not a quiet success.
