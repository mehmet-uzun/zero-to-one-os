---
name: staged-action-queue
description: "Stage an automation's side-effecting actions (send, publish, spend, delete, live config) as proposal packets in a file-based approval queue; human approves, then apply, read back, measure. TR: onay kuyruğu, insan onayı, öneri paketi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Staged action queue

Workflow-level pattern for any automation (scheduled loop, pipeline, agent) that can reach an irreversible or externally visible action: the automation never performs it directly, it writes a proposal packet; a human approves; a separate apply step re-verifies, acts, reads back, and later measures the impact. This is data-level review, not a permission hook.

## When to use

- A loop, pipeline or agent would send messages, publish, spend or shift budget, delete or suppress records, or change live settings.
- You need an audit trail of what was proposed, who approved, what was applied, and whether it worked.
- A resumable pause-for-approval step in a multi-step flow (see "Pause and resume envelope").

## When not to use

- A single interactive action the user just asked for in chat: do it directly after confirming.
- Read-only analysis, drafting and local staging: these are autonomous and need no packet.
- Tool-level allow/deny of shell or file access: that is a permission setting, not a queue.

## Two-tier action model

| Tier | Actions | Rule |
|---|---|---|
| 1 autonomous | read, analyze, diff, score, draft, stage | Run unattended. |
| 2 gated | spend, shift budget, send, publish, delete or suppress, change live account settings | Stage a packet. Run without a per-action check only when the user explicitly authorized that action class AND it is bounded by caps and an allowlist (see Guardrails). |

If consent, permission or terms-of-service compatibility cannot be confirmed, the stop condition is "do not act": stage for a human.

## Queue layout

```
.agents/queue/pending/<id>.md      proposed, waiting for a human
.agents/queue/approved/<id>.md     approved, not yet applied
.agents/queue/applied/<id>.md      applied and read back, waiting for the measurement date
.agents/queue/closed/<id>.md       measured and closed
.agents/queue/rejected/<id>.md     rejected by the human
```

`<id>` is `YYYYMMDD-<short-slug>`. A packet moves between folders only by `scripts/queue.py move` (or an equivalent file move) so the folder always equals the status. Packet fields: [references/packet-template.md](references/packet-template.md).

## Steps

1. **Classify** every action the automation can take (Tier 1 or 2). Tier 2 goes through steps 2 to 8.
2. **Prove the target read-only** before writing the packet: query the target system and record what you saw (account, site, list size, current value). Do not infer the target from a name or a default.
3. **Write the packet** (`python3 scripts/queue.py new <slug>` creates the skeleton in `pending/`). Required: what, target plus its read-only evidence, preview or diff, rollback command, risk, caps and allowlist, expiry (`expires`), measurement plan (metric, source, baseline value, due date, success threshold).
4. **Check cooldown and in-flight** state: do not stage a second action on the same entity inside its cooldown window, and do not stage one that conflicts with an open `in_flight` item (see [references/state-and-logging.md](references/state-and-logging.md)).
5. **Ask for approval** and stop. State the real effect in plain words: what changes, on what, for how many items, and how to undo it. A tool's generic approval prompt is not consent; the human must see the packet. If unsure whether something writes, count it as a write.
6. **Apply** (only for `approved/`): re-verify the target against the packet evidence and that `expires` has not passed; if either fails, move the packet back to `pending/` with a note and stop. Perform the action, then read the result back from the target system. Record the read-back in the packet and move it to `applied/`.
7. **Measure** at the due date (`python3 scripts/queue.py due`): read the metric from the named source, compare with baseline and threshold, write the result in the packet, move it to `closed/`, and append a lesson candidate (what to repeat or change) to your lessons file for human review. Never promote a lesson to a rule automatically.
8. **Flag staleness**: `python3 scripts/queue.py stale --days 3` lists pending packets older than the limit; surface them instead of letting them rot.

## Guardrails

- **Spend**: hard daily or weekly ceiling the automation can never exceed (halt and alert when approached); per-run change limit (for example at most 20 percent of a budget moves in one run); allowlist of accounts or campaigns eligible for autonomous change; judge paid changes on revenue or return, never on a proxy metric alone.
- **Send and publish**: staging queue by default; auto-drafting is fine, auto-publishing is not unless explicitly authorized. Per-run and per-recipient volume caps. Check suppression, unsubscribe and do-not-contact lists first. Do not auto-post where platform rules or bot detection apply (owned social accounts, press pitches, community replies): stage for a human.
- **Personal data**: process only on a lawful basis, pull the minimum needed, honor deletion and opt-out requests at once, satisfy applicable email, privacy, advertising-disclosure and platform rules. Logs and state hold internal IDs or hashes, never raw personal data. Keep exports and drafts out of synced or shared locations unless intended.
- **Always escalate to a human** regardless of authorization: crisis or negative brand mentions and complaints, legal, medical or financial-sensitive replies, high-value or strategic accounts, anomalies in revenue or spend (flag, do not self-correct), anything that deletes data or contacts a large audience at once.
- **Kill switch**: every scheduled automation needs a documented manual off switch and a fast way to stop all of them (disable the schedule, or a global flag every body checks). One you cannot stop quickly is a liability.
- **Partial success**: a partly delivered send that is re-run delivers the first part again. Record per-item delivery in the packet and re-run only the remainder.

## Variant: channel release file

For a recurring, low-risk action on one channel, the human can release that channel once instead of approving every packet: one row per channel and verb in a human-only `RELEASES.md` (since, expires, caps, approved_by). Every channel ships held; a row with no `approved_by` (empty, a dash or a placeholder such as `tbd`; or, with `--owners`, an unlisted name), a commented-out or fenced row, an unreadable date or a verb outside `publish, post, send, submit, spend, delete` counts as held; a release never bypasses the permission mode, send and publish hooks, suppression, caps or the budget gate; credentials have no release; on LinkedIn a file can release only `publish` and `post` (an allowlist, so comments, replies, likes, invites, endorsements and messages under any name stay held). Ask `python3 scripts/queue.py released <channel> <action> --owners <owner>` (exit 0 released, 1 held) before acting; a released item still gets a packet, a cap check, a read-back and a line in the brief. Format and flow: [references/channel-releases.md](references/channel-releases.md).

## Pause and resume envelope

When a pipeline engine can pause for approval, use a fixed JSON result envelope with a version number so callers can parse it:

```json
{"protocolVersion": 1, "ok": true, "status": "needs_approval", "output": [],
 "requiresApproval": {"prompt": "Send 3 draft replies?", "items": [], "resumeToken": "<opaque>"}}
```

`status` is `ok`, `needs_approval` or `cancelled`. Show `prompt` and `items` to the human; on approval resume from the same point with the token (`approve: true`), on refusal resume with `approve: false`. Pipeline execution between gates stays deterministic; use this only for repeatable multi-step automations, not for a single one-off action.

## Verification

- Every applied packet has a recorded read-back from the target system; any numeric claim ("42 sent") comes from that read-back or the effect step's real output. If it could not be read, write "not verified".
- `python3 scripts/queue.py list` shows no packet in a folder that disagrees with its `status` field (exit code 1 otherwise).
- `python3 scripts/queue.py due` and `stale` run clean on the queue, and each closed packet holds a measured result.
- Pre-launch checklist: every action classified; Tier 2 staged or bounded by explicit authorization plus caps plus allowlist; spend caps set; suppression checked and volume caps set; compliance satisfied with "do not act" as the fallback; no raw personal data in state or logs; escalation cases routed; kill switch documented.

## Pitfalls

- Staging a packet whose target was inferred, not queried.
- Treating the engine's approval card as consent without showing the real effect.
- Applying after the expiry or after the target changed since the evidence was captured.
- Measuring with a different metric or source than the plan named, or moving the baseline afterwards.
- Starting a second action on the same entity inside its cooldown, or alongside an open in-flight one.
- Letting packets pile up unreviewed; a queue nobody reads is the same as no approval at all.
- Deleting the tool or workflow that did the job without asking.

## References

- [references/packet-template.md](references/packet-template.md): packet fields and an example.
- [references/state-and-logging.md](references/state-and-logging.md): cooldown, in-flight, watermark and run log.
- [references/channel-releases.md](references/channel-releases.md): standing per-channel release file, defaults and flow.
- `scripts/queue.py`: `new`, `list`, `move`, `due`, `stale`, `released` (Python 3 standard library only).
