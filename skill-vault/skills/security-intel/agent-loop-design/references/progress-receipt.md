# Progress receipts: ran, delivered, worked

A loop that only logs "ran" cannot tell busy from useful. Keep three facts apart and never collapse them into one word:

| Fact | Question | Recorded in | Values |
|---|---|---|---|
| Execution | Did the run start, finish, skip or crash? | run record (one line per run) | `ok`, `partial`, `failed`, `skipped-*`, `blocked-*` |
| Delivery | Did something usable come out, and was it checked against an explicit acceptance test? | progress receipt | `advanced`, `completed`, `blocked`, `quiet` |
| Business result | Did the outcome the work exists for move, on evidence? | progress receipt | `unknown`, `unmeasured`, `inconclusive`, `improved`, `no-improvement`, `worse` |

Delivery and business result are independent: a completed article with an unmeasured effect is normal; an improved metric with no delivery this period is possible. A healthy execution record with no receipt is "unknown", never green.

## Rules

1. **A receipt names the deliverable, not the bookkeeping.** Artifacts are files a person or another step uses (a report, a draft, a fixed page, a packet). State files, leases, receipts and the run log are not deliverables.
2. **Advanced or completed only after an explicit acceptance check.** The helper hashes artifacts to prove they exist and changed; a hash does not prove quality. Read the artifact. Re-dating a file or rephrasing an unchanged recommendation is not progress.
3. **Measured business results cite their evidence.** `improved`, `no-improvement` and `worse` need `result_evidence` pointing at one of the artifacts, and that artifact cites the observations. Never convert a raw count (events, clicks, drafts, sends) into a sale, a resolution or a causal lift. Insufficient evidence is `inconclusive`, never "no effect".
4. **`expected` comes from the plan, not from the outcome.** Set it from the schedule, the queue and existing commitments: a promised asset blocked on approval is still expected; a quiet monitoring period with nothing due is not.
5. **Verify before you block.** Before naming a blocker, check it again against the sources you are allowed to read this run (a connected read, an owned signed-in page). Respect login walls and explicit denials; do not route around them. Record the blocked step, kind, owner, evidence, when you verified it, the next action and the next checkpoint. A blocker unchanged across periods needs a new recovery attempt, a smaller independent deliverable, or one precise request to the owner, not the same line again.
6. **A held step does not stop independent work.** A publish waiting for approval does not prevent drafting, previewing, testing or verification; an evidence floor for picking a winner does not prevent preparing the next hypothesis.
7. **Skips write no receipt.** A gate skip is neither a productive run nor an extra eligible period.
8. **Stalled is computed, not felt.** Fold receipts per period (retries inside a period count once). Count expected periods, newest first, with no `advanced` or `completed` receipt whose artifact hashes changed since the last receipt for the same work. That count at or above the threshold (default 2) is `stalled`, above zero `at-risk`, zero `on-track`, no receipts `unknown`.

## Template

Input for `scheduled-run-gate`'s `scripts/progress_receipt.py record --file <this> --base <folder the artifact paths are relative to>`:

```json
{
  "schema": 1,
  "routine": "weekly-report",
  "period": "2026-W42",
  "observed_at": "2026-10-13T09:41:00+03:00",
  "work_id": "weekly-ops-report",
  "expected": true,
  "delivery": "completed",
  "business": "unmeasured",
  "summary": "Weekly report with run counts per routine and three stale approval packets named",
  "artifacts": ["tasks/reports/131026-ops.md"],
  "blockers": [],
  "next_action": "Owner reviews the three stale packets",
  "next_check": "next eligible period"
}
```

Blocker entry (when `delivery` is `blocked`, or for a blocked step inside an otherwise advancing run):

```json
{"key": "console-access", "step": "read search console", "kind": "access", "owner": "owner",
 "evidence": "read returned 401 at 09:38", "verified_at": "2026-10-13T09:38:00+03:00",
 "next_action": "owner re-authorizes the read connector", "next_check": "2026-10-14"}
```

`kind` is one of `permission`, `access`, `input`, `evidence`, `dependency`. Keys stay stable across retries so the same blocker is recognized, not refiled. Keep secrets and personal details out; point to local evidence instead of copying it.

Health: `progress_receipt.py health --routine <id> --receipts <store> --json`.

## Shell-free fallback

Without a shell, do the same checks with file tools: write the receipt once, never overwrite it, list the artifact paths you actually opened, and mark hash verification "unavailable" rather than inventing hashes.
