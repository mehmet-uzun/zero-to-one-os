---
name: runbook-postmortem
description: "Write or validate an ops document: runbook, SOP, on-call guide, escalation steps, setup wizard for manual steps, or a blameless incident postmortem write-up with 5 whys and owned actions. runbook, SOP. Operasyon prosedürü, olay postmortem'i yaz; canlı olay yönetimi ya da proje başarısızlığı değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Runbook, SOP and postmortem

Write and validate operational procedures that a responder can follow under pressure, and the blameless postmortems that feed them. Every mode shares one discipline: a named owner, observable signals, a rollback or an explicit escalation, and evidence for every claim.

| Mode | Output | Proof it is done |
|---|---|---|
| Runbook or SOP | `runbook.md` from [templates/runbook.md](templates/runbook.md), or an SOP from `scripts/sop_generator.py` | `scripts/runbook_validator.py --min-score 80` exits 0 |
| Setup wizard (executable runbook) | a bash script from [templates/wizard.sh](templates/wizard.sh) | `bash -n` passes, values traced statically |
| Postmortem | from [templates/postmortem.md](templates/postmortem.md) or [templates/postmortem-short.md](templates/postmortem-short.md) | postmortem checklist below passes; related runbooks updated |

## When to use

- Writing a runbook for a service or an alert, an on-call guide, or an escalation matrix
- Writing an SOP for a recurring operational or business process (access provisioning, vendor offboarding, customer escalation)
- Validating an existing runbook before it goes into rotation, or after a system change
- Turning a manual procedure that only a human can perform (dashboard clicks, credential creation, CI secrets, an irreversible cutover) into a guided wizard script
- Writing the postmortem after a production incident is resolved, including near misses, and updating runbooks from its actions

## When not to use

- An incident is happening now: the `/incident-response` command runs triage, mitigation and status updates, then hands the write-up to this skill.
- A project, launch, decision or goal failed (not a production incident): failure-postmortem.
- The agent can perform the steps itself: do them; do not build a wizard.
- Choosing or executing a deploy, canary or rollback strategy: safe-deploy. Defining alerts, SLOs and error budgets: reliability-slo.
- Finding orphaned or stale pages across a whole wiki, or deciding where docs live: docs-governance.
- Reviewing an existing doc's prose and accuracy against code: the doc-reviewer recipe.

## Requirements

- `python3` 3.8+ (standard library only) for `scripts/runbook_validator.py` and `scripts/sop_generator.py`. Paths are relative to this skill's folder. Verify the scripts with `python3 -m unittest discover -s tests -v` from this folder.
- `bash` for the wizard. Optional: `shellcheck`; the code-hosting CLI (`gh`) only if the wizard sets CI secrets or variables.
- No paid service is needed.

## Steps

### Runbook or SOP mode

1. **Read before writing.** Collect what the repository already knows: existing runbooks, the service README, deploy config, CI workflows, alert definitions, dashboards linked from code, health endpoints, CLI help. Never invent a command, URL, dashboard or contact; write `TODO(<owner>)` and list it in the hand-off.
2. **Settle the open questions one at a time.** For what the repository does not answer, ask the forcing questions in [references/runbook-guide.md](references/runbook-guide.md#forcing-questions) with a recommended answer each: owner, last verified and review cadence, the observable success signal per step, rollback per state-changing step, location and inbound links, regulatory regime, the 2-3 most common failure modes.
3. **Pick the skeleton.**
   - Service or alert runbook: copy [templates/runbook.md](templates/runbook.md) (metadata, quick checklist, impact, alert table, triage, procedures, verification and rollback, communication, escalation matrix, failure modes).
   - SOP for a process: write the metadata JSON and generate the 5W2H skeleton ([references/sop-5w2h.md](references/sop-5w2h.md)):
     ```bash
     python3 scripts/sop_generator.py --input sop.json --profile ops > sop.md      # profiles: ops support finance hr it regulated
     ```
4. **Write every step with the six attributes:** named owner, expected duration, observable success signal, observable failure signal, rollback (or "cannot be rolled back, escalate to <name>"), escalation contact. Every command block states its prerequisites, the expected output and what to do if it fails. Before any destructive command: a warning, a dry count with a threshold, then the execute command with the identical filter. Details: [references/runbook-guide.md](references/runbook-guide.md).
5. **Cover failure, not only the happy path.** Document the 2-3 most common ways the procedure gets stuck, each with its own detection signal and recovery.
6. **Communication and escalation.** Separate the incident lead from the communicator; include the 15-minute status update template and an escalation matrix with time limits.
7. **Staleness control.** Fill the metadata block: owner, last verified (YYYY-MM-DD), review cadence, and the monitored files whose change makes the runbook stale (deploy config, CI, schema and migrations, runtime config).
8. **Validate.**
   ```bash
   python3 scripts/runbook_validator.py --input runbook.md --min-score 80
   ```
   80 and above is safe to use, 60-79 use with caution, below 60 not safe. Fix every MUST-FIX item and every document warning. The validator checks structure, not truth.
9. **Dry-run and place.** Walk the runbook in staging (or as a read-only walk-through when staging is not available) and record the date as "Last verified"; never test destructive steps against production. Store it at the canonical docs location and link it from at least two places (service README, on-call index, parent SOP).

### Setup wizard mode

1. **Scope from the repository.** Read `.env.example`, README, compose files, framework config and CI workflows; every `secrets.NAME` or `vars.NAME` reference is a value the wizard must produce. For a cutover, list current state, target state and the irreversible actions in between.
2. **Confirm the plan.** Show the ordered stage list and, for each value, where the human gets it, where it is written (`.env`, CI secret, both, nowhere) and whether it is secret. Wait for the user's confirmation.
3. **Map each journey** precisely (URL, clicks, where the value appears). Unknown interfaces: check the provider's docs or mark the step approximate; never invent click paths.
4. **Author** by copying [templates/wizard.sh](templates/wizard.sh) and writing only below the `STAGES` marker: `open_url` before asking, `ask_secret` for secrets, `write_env` for persisted values, `set_secret` only for names CI references, `confirm` before anything irreversible, one task per stage. Helper table and rules: [references/setup-wizard.md](references/setup-wizard.md).
5. **Verify statically** (`bash -n`, `shellcheck` if installed, executable bit, `.env` git-ignored, every `set_secret` name present in a workflow). Do not run the wizard yourself; it waits for human input.
6. **Hand off** the run command; the wizard is ephemeral unless the user wants it committed and linked from the README.

### Postmortem mode

1. **Confirm the trigger and gather evidence first.** SEV1 or SEV2, customer-facing outage over 15 minutes, data loss or security incident, a severe near miss, a novel failure mode, or unusual intervention. Collect the incident notes, alerts, deploy history, chat log and dashboards before writing. Start within one or two days.
2. **Choose the template:** [templates/postmortem.md](templates/postmortem.md), or [templates/postmortem-short.md](templates/postmortem-short.md) for a minor incident.
3. **Build the timeline:** UTC timestamps, one event per row, each with a source; include decisions and why they were made. Derive duration and detection delay from it.
4. **Analyze blamelessly.** Ask "what conditions allowed this", never "who". Run the 5 whys with an evidence line for every answer and stop at a systemic cause the organization can change; "human error" is never a root cause. Separate root causes from contributing factors, and record where you got lucky. Guide: [references/postmortem-guide.md](references/postmortem-guide.md).
5. **Detection and response:** what worked, what did not, and the detection gap (time from cause to first signal).
6. **Actions:** specific and achievable, each typed prevention, detection or mitigation, with priority, a named owner, a due date and a ticket. Include at least one detection or mitigation action. Every action that changes a procedure names the runbook it updates.
7. **Prose:** keep the incident sequence, evidence, causal chain, impact and prevention; delete persuasion, blame, adjectives and implementation detail that does not establish causality.
8. **Close the loop.** Review the draft (optionally in the 60-minute meeting format), finalize, track actions to closure, and update the related runbooks and their "Last verified" date.

## Verification

- **Runbook:** `python3 scripts/runbook_validator.py --input runbook.md --min-score 80` exits 0 with no document warnings; every command block has prerequisites, expected output and a failure branch; destructive steps have a dry count; `grep -n "TODO(" runbook.md` lists only items reported to the user.
- **SOP:** `grep -n "_(fill in" sop.md` prints nothing; the validator passes with `--min-score 80`.
- **Wizard:** `bash -n` exits 0; `shellcheck` is clean or each warning is explained; the secret-name cross-check prints nothing.
- **Postmortem:** every timeline row has a timestamp and a source; every "why" has evidence; root cause is systemic; every action has type, owner, due date and ticket; at least one detection or mitigation action; no person named in a blame position; related runbooks linked and updated.

## Pitfalls

- "The team owns it", "verify the service is up", "rollback: see runbook X" chains, "escalation: engineering".
- A validator score of 100 does not mean the commands are right; dry-run them.
- Happy path only; a single runbook for four different triggers.
- Destructive commands without a dry count; testing destructive steps in production.
- Runbooks never verified outside an incident, or last verified before a re-architecture.
- Generating many SOPs without a named owner each.
- Regulatory overlays are reminders, not compliance advice.
- Wizard: editing the library, inventing dashboard paths, `set_secret` for values CI never reads, running it yourself, one mega-stage.
- Postmortem: blame, stopping at the first cause, no actions, unrealistic actions, no follow-up, skipping small incidents.

## References

- [references/runbook-guide.md](references/runbook-guide.md): six attributes, forcing questions, command blocks, destructive operations, structure, severity, communication, staleness and validation cadence, anti-patterns
- [references/sop-5w2h.md](references/sop-5w2h.md): 5W2H sections, generator usage, metadata JSON, profiles, overlays
- [references/postmortem-guide.md](references/postmortem-guide.md): triggers, cadence, blameless language, timeline, 5 whys example, improvement types, actions, meeting flow, anti-patterns
- [references/setup-wizard.md](references/setup-wizard.md): wizard procedure, helper table, static verification
- [scripts/runbook_validator.py](scripts/runbook_validator.py), [scripts/sop_generator.py](scripts/sop_generator.py)
- [templates/](templates/): runbook, postmortem, short postmortem, wizard
