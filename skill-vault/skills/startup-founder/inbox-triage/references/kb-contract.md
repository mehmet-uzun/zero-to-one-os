# Triage knowledge base contract

The first-run setup writes these items into one directory (the KB dir; suggest `<workspace>/Email/` or any path the user names, never a path invented silently). Every triage run reads them. Names and headings must stay exactly as below. `python3 scripts/kb_check.py --kb-dir <dir>` validates the shape.

| Item | Required | Written by setup section | Triage use |
|---|---|---|---|
| `email-taxonomy.md` | yes | 2 and 7 | classification, report preferences |
| `email-patterns.md` | yes | 3 | reply voice, templates, hard rules |
| `evaluation-framework.md` | only if the inbox gets pitches | 4 | take / consider / pass / flag decisions |
| `rate-card.md` | only if the user has fixed pricing | 4 | counter-offers |
| `blocklist.md` | yes (seeded, grows) | 5 | auto-skip senders and patterns |
| `tracker.md` | yes (seeded, updated every run) | 6 | follow-ups, deadlines, open loops |
| `triage-log/` | yes (empty directory) | 6 | one log file per run |

## Shapes

`email-taxonomy.md`: `# Email Taxonomy`, `## Categories` (per category: Signals, Default action, Typical volume), `## Report Preferences` (delivery format: email-draft-to-self, file-in-workspace or chat-summary-only; detail level: 30-second-scan, detailed-breakdown or both; always-shown-first rules).

`email-patterns.md`: `# Email Patterns`, `## Voice Register`, `## Pet Peeves (Forbidden Tokens)` (only from the user's own answer, never inferred from samples), `## Sign-Offs`, `## Persona Context` (single-user, delegated, multi-persona), `## Typical Reply Length`, `## Hard Rules`, `## Voice Patterns (Extracted from Samples)`, `## Templates`, `## Voice Calibration Status` (samples collected or "calibration may need iteration").

`evaluation-framework.md`: `# Evaluation Framework (Opportunity Emails)`, `## Gut Filter`, `## TAKE-IT Signals`, `## PASS Signals`, `## Decision Tree`, `## VIP List`, `## Negotiation Posture`.

`rate-card.md`: `# Rate Card`, `## Standard Pricing`, `## Terms`, `## Negotiation Posture`, `## Counter-Offer Patterns`.

`blocklist.md`: `# Blocklist`, `## Sender / Domain Auto-Skip` (entry, reason, date added), `## Decline Patterns`, `## Recently Removed (User Overrode)`.

`tracker.md`: `# Tracker`, `## Active Follow-Ups` (table: item, context, deadline, status), `## Overdue`, `## Waiting On Me (Open Loops)` (see SKILL.md), `## Resolved (Recent)`, `## Update Log`.

## Rules

- Never store passwords, full account numbers, government IDs or tokens. Write `[stored separately by user]` instead.
- Reference sensitive threads by id, not by pasted body.
- Re-running setup on an existing KB asks per file: replace, merge or skip. Never overwrite silently.
- A missing required item stops triage and points to the first-run setup. A missing conditional item skips its step; do not invent a framework or rate card.
