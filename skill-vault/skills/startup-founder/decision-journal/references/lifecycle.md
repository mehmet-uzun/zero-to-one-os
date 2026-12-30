# Lifecycle: conflicts, freeze, execution, hook

## Two layers of memory

- **Raw** (`raw/`): full working notes and debates, including rejected arguments. Never auto-loaded; open only on request. Archive after 90 days into `raw/archive/<year>/`.
- **Approved** (`records/` plus `INDEX.md`): only what the decision owner approved. This is the only layer loaded in later sessions, so old debates cannot bleed into new ones as false consensus. Append-only; supersede, never delete.

## Conflict check before writing a record

1. **DO_NOT_RESURFACE.** A new proposal matches an option rejected earlier. Block it: "rejected on DATE because REASON. To reopen, the owner must explicitly say reopen TOPIC from DATE."
2. **Topic contradiction.** Two active decisions on the same topic with different conclusions.
3. **Owner conflict.** The same action assigned to different people in different records.

On a conflict show: new text, conflicting text with date, and the options (supersede the old one, merge, defer to the owner). Set `supersedes` on the new record and `superseded_by` on the old one only after the owner chooses.

## Cooling-off lock (optional)

Use after an irreversible or costly-to-reverse call, after a split opinion, after a gut-feel override of consistent advice, or during a transition where the strategy must stay stable. It protects against impulse, not against reality.

| Decision type | Default lock |
|---|---|
| Funding round size or lead choice | 30 days |
| Pricing change | 60 days |
| Market entry or exit | 90 days |
| Layoff or restructuring | 30 days |
| Strategic pivot | 90 days |
| Hiring or firing a senior person | 60 days |
| Letter of intent on an acquisition | 30 days |
| Other | owner chooses |

Mechanics: set `status: FROZEN` and `frozen_until: YYYY-MM-DD` in the record front matter, plus the override condition ("kill criterion X fires, or owner releases with a stated reason"). While locked, refuse to re-open the topic. Early release is logged in the record (`released_early: DATE reason`) so the review can audit discipline. If a kill criterion fires, the lock releases automatically and the next step is a review (see post-mortem.md).

## Execution skeleton (12 weeks)

Input: an approved record. Output: `execution/<date>-<slug>.md` (optional folder).

1. Copy success and kill criteria verbatim under "Outcome (binding)".
2. Split the chosen option into 3 to 6 workstreams, one named owner each, with one success metric each.
3. Work backward from the day-90 checkpoint to 12 weekly milestones, each with an owner and an observable definition of done.
4. Cadence: weekly 15-minute owner check, bi-weekly cross-workstream sync, checkpoints at day 30, 60 and 90.
5. Risk register (risk, likelihood, impact, owner, mitigation), seeded from the recorded dissent.
6. Kill-criteria watch: every checkpoint re-reads each kill criterion against actual numbers.

## Stale-decision scan

A record is stale when: `revisit` is today or earlier and status is not REVIEWED or SUPERSEDED; `kill_triggered: true`; or `frozen_until` has passed while status is still FROZEN. Run `python3 scripts/stale_decisions.py --dir <archive>`. Each stale item should lead to one of: run a review, write a fresh decision, or move the revisit date with a reason.

## Hook example (opt-in)

To print the stale list at session start, add to the user's own hook settings (the user decides; this skill does not install it):

```json
{"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python3 /path/to/decision-journal/scripts/stale_decisions.py --hook"}]}]}}
```

Set `DECISION_JOURNAL_DIR` in the environment if the archive is not at the default location.
