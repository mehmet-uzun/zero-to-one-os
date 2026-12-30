# The brief: one account per cycle

Recurring work reports through one short brief per cycle, written to a file and delivered by the one route the owner reads (a dashboard, the owner's own thread or inbox). No extra notification stream, no message per quiet run. The brief is reconciled from the run log, the progress receipts, the approval queue and the candidate queue, never written from memory.

## Template

```markdown
# <date>

## Today
- <card or work id> <scope>: <the one thing that will be done today>, <path of the deliverable or queue file>

## Waiting on you
- <card or packet id> needs your hand: <the exact action, where, and what happens after you do it>
- <routine> assumed <assumption>; correct it with one line in <file> under Corrections if wrong
- candidate pending: <instruction change proposed by a run, path of the candidate>

## Blocked
- <blocker key>: <step> blocked on <kind> since <date>, verified <date>; next: <action> by <owner>, check <date>

## Health
- execution: <n ok, n partial, n failed, n skipped> since last brief (<path of run log>)
- delivery: <routine> <on-track | at-risk | stalled | unknown> (<path of receipts>)
- business: <only measured results with their evidence path; otherwise omit the line>

## What changed
- <approved instruction or schedule change since the last brief, with its change log entry>
```

Turkish headings, when the owner reads Turkish: `Bugün`, `Senden bekleyen`, `Engelli`, `Sağlık`, `Ne değişti`.

## Rules

- **At most 30 lines.** Omit a section that has nothing; never write "nothing to report" lines.
- **Every item points somewhere**: a card id, a packet id or a file path. A line the owner cannot act on or open is noise.
- **Numbers carry their source on the same line** (a path, a URL or a parenthesised source). A count with no source is a claim, not a fact.
- **"Waiting on you" holds only what only the owner can do**: approvals, credentials, a decision, a correction to an assumption. Things the loop can still do itself do not belong here.
- **"Blocked" lists verified blockers only** (see progress receipts, rule 5); an unchecked channel is reported as unchecked, never as quiet.
- **Keep the three facts apart**: execution health, delivery health and business result each have their own line. A run that executed fine but delivered nothing is visible as such.
- **Assumptions are surfaced, not buried**: an ambiguous call the loop made on its own appears once as a one-line correction offer.
- **What changed lists approved changes only.** Proposed changes to instructions appear under "Waiting on you" as candidates; nothing proposed is reported as done.
- **One push, only when the owner is the blocker and waiting costs something** (an expired login, a credential, a broken measurement while money is being spent, a lock left by a dead run). Once per problem, inside working hours. Everything else waits for the brief.
- **Delivery is not a send.** Writing the brief to the owner's own thread, inbox or dashboard is delivery; the brief never goes to anyone else.
