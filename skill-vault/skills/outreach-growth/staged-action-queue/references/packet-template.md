# Proposal packet template

One Markdown file per proposed action. Front matter is flat `key: value` lines (no nesting) so the helper script can read it.

```markdown
---
id: 20260101-pause-low-roas-campaign
status: pending
created: 2026-01-01
expires: 2026-01-04
action: pause one paid campaign
tier: 2
due: 2026-01-15
metric: blended return on ad spend
source: ads platform report, last 7 days
baseline: 1.4
threshold: >= 2.0 or spend down 30 percent with revenue flat
---

## What
Pause campaign "Acme Spring Search" (id 123).

## Target and read-only evidence
Account Acme-EU, campaign 123, state ENABLED, spend last 7 days 410, return 1.4.
Query used: <command or report name>, run <timestamp>.

## Preview or diff
status: ENABLED -> PAUSED. Nothing else changes.

## Rollback
<exact command or UI path that re-enables it>

## Risk
Loses about 5 percent of weekly leads if the return estimate is wrong.

## Caps and allowlist
Campaign is on the allowlist; per-run budget change limit 20 percent; daily ceiling unchanged.

## Measurement plan
Metric, source, baseline, due date and threshold are in the front matter. Measure at the due date; do not change them afterwards.

## Approval
approved_by:
approved_at:
note:

## Apply log
applied_at:
read_back (what the target system showed after the action):

## Result
measured_at:
value:
verdict: met / not met / inconclusive
lesson candidate:
```

Rules for the fields:

- `expires` is the last day the proposal is valid. Apply refuses after it.
- `baseline` is captured when the packet is written, from the named `source`.
- A rejected packet keeps its reason in `note`.
- Personal data in a packet: IDs or hashes, not names, emails or phone numbers.
