# Runbook guide

A runbook is the executable artifact an operator follows under time pressure. It is not a textbook (no theory), not an SOP (the SOP describes the process; the runbook gives the exact steps and signals at execution time), and not a postmortem (a postmortem explains a past incident; a runbook prescribes future actions).

## The six attributes of every step

| # | Attribute | Good | Bad |
|---|---|---|---|
| 1 | Named owner | "Platform on-call rotation (platform-primary)", "Communications lead (comms@acme.example)" | "the team", "ops", "engineering" |
| 2 | Expected duration | "2 minutes", "30 seconds" | "quick", missing |
| 3 | Observable success signal | "HTTP 200 from `/healthz`", "ticket moves to Resolved", "rollout status prints `successfully rolled out`" | "service is up", "looks good" |
| 4 | Observable failure signal | "health check returns 5xx for 3 consecutive probes", "no acknowledgement after 2 minutes" | missing (most runbooks only document success) |
| 5 | Rollback path | the undo procedure, or "cannot be rolled back, escalate to <named person>" | missing, or "see runbook X" that points to runbook Y |
| 6 | Escalation contact | named person, role with contact, or named rotation, with a time limit | "engineering" |

A silent absence of rollback is the most dangerous gap. A rollback chain must end in this runbook or in a named escalation contact.

## Forcing questions

Ask one at a time, each with a recommended answer, and only for what the repository does not already answer. Do not open the next question until the current one is settled.

1. **Who is the named owner, and do they know they own it?** Recommended: one person or one named rotation, who agreed.
2. **When was it last verified, and what is the review cadence?** Recommended: verified within 12 months (shorter in regulated contexts), cadence written in the metadata block.
3. **For each step, what output tells you it worked?** Recommended: a concrete check: status code, log line, metric value, ticket state.
4. **What is the rollback for each step that changes state?** Recommended: an undo procedure, or an explicit "cannot be rolled back, escalate to X".
5. **Where does the document live, and what links to it?** Recommended: the canonical docs location with at least two inbound links (service README, on-call index, parent SOP).
6. **Which regulatory regime applies?** Recommended: an explicit answer; if "none", confirm by listing the data classes the process touches.
7. **Besides the happy path, which 2-3 failure modes are documented?** Recommended: the most common ways the procedure gets stuck, each with its own recovery.

## Command blocks

Every command a responder runs carries four things:

```bash
# Prerequisites: CLI installed, context points at the production cluster
<command>
# Expected output: all instances Running, 0 restarts in the last 10 minutes
# If this fails: <how to fix the prerequisite, or which step to jump to>
```

- Commands are copy-pasteable: no unexplained placeholders; variables are named and set in a previous step.
- After every critical step, a health check.
- Prefer read-only checks before any change.

## Destructive operations

Before a command that deletes, terminates, truncates or overwrites:

1. A warning line naming the consequence.
2. A dry run or count with the same filter, and a threshold ("continue only if fewer than 50").
3. The execute command with the identical filter.
4. A post-check that the affected count matches the dry count.

Never test a destructive step against production to "see what happens".

## Structure of a service or alert runbook

1. Metadata: owner, last verified, review cadence, monitored files, severity tier, related links
2. Quick checklist mirroring the section numbers
3. Overview and impact questions (who is affected, what share of traffic, financial or data impact, blast radius)
4. Detection: alert table (alert, what it means, first response, severity) and dashboard links
5. Triage in the first 5 minutes: symptom, likely cause, which section
6. Procedures, one step per action, six attributes each
7. Verification and rollback
8. Communication
9. Escalation matrix (condition, escalate to, contact, within)
10. Failure modes of the runbook itself
11. After the incident: postmortem link, update the runbook

[templates/runbook.md](../templates/runbook.md) follows this structure in the format `runbook_validator.py` parses.

## Severity levels (example; use the organization's own scale when it exists)

| Level | Impact | Response | Example |
|---|---|---|---|
| SEV1 | complete outage or data loss | 15 minutes | production down |
| SEV2 | major degradation | 30 minutes | critical feature broken |
| SEV3 | minor impact | 2 hours | non-critical bug |
| SEV4 | minimal impact | next business day | cosmetic issue |

## Communication

- Separate the incident lead (fixes) from the communicator (posts updates, answers stakeholders).
- Update every 15 minutes even when nothing changed: status (investigating, mitigating, monitoring, resolved), impact, what is happening now, time of the next update.
- Keep initial, update and resolution message templates in the runbook so nobody writes them under stress.

## Staleness and validation

- Runbooks rot faster than the systems they describe. Record "Last verified" and "Review cadence" at the top.
- Link the runbook to the files whose change makes it stale: deployment config (charts, IaC, platform config), CI pipelines, data schema and migrations, runtime and environment config. When one of them changes, re-verify the runbook. A file-watch hook (the doc-drift-hook component) can remind automatically.
- Dry-run in staging before the runbook goes into rotation, then on a fixed cadence:
  1. Execute the commands in staging.
  2. Compare outputs with the documented expected output.
  3. Test the rollback paths.
  4. Confirm owners and escalation contacts still exist.
  5. Update "Last verified".
- Update the runbook after every incident and postmortem that touched it.

## Anti-patterns

- "The team owns it": name a person or a named rotation.
- "Verify the service is up": state the check.
- "Rollback: see runbook X": the chain must terminate.
- "Escalation: engineering": which person or rotation, and within how long.
- One runbook covering four trigger conditions, so the responder must read all four to find theirs: split it.
- Happy path only.
- Runbook last verified before the system was re-architected.
- Steps that work in staging but assume healthy-environment preconditions; add a prerequisite check and an "if this fails" line.
- Generating many SOPs or runbooks without a named owner for each; unowned documents rot within months.
- Treating a validator score of 100 as proof that the content is right.
