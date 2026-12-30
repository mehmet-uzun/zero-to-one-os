# Store format

One Markdown file. Sections in this order; unknown sections are preserved.

```markdown
# Tasks

## P0 Urgent
## P1 Today
## P2 This week
## P3 Backlog
## Waiting for
## Delegated
## Deferred
## Completed
```

## Task line

```
- [ ] <!-- id: t-20261007-01 --> Send draft budget to finance (due: 2026-10-09; next: open the sheet and export PDF; note: from Acme email 2026-10-06)
```

Fields in the trailing parentheses, `;` separated, all optional except the description: `due`, `next`, `note`, `every`, `since`, `follow-up`, `who`, `deferred until`, `reason`, `completed`.

## Examples

Waiting for:
```
- [ ] <!-- id: t-20261007-02 --> Signed contract from Acme legal (who: Dana; since: 2026-10-05; follow-up: 2026-10-08)
```
Delegated:
```
- [ ] <!-- id: t-20261007-03 --> Prepare onboarding checklist (who: Sam; since: 2026-10-07; follow-up: 2026-10-14)
```
Recurring (stored in its priority section, next occurrence only):
```
- [ ] <!-- id: t-20261007-04 --> Weekly report to team (due: 2026-10-12; every: weekly mon)
```
Deferred:
```
- [ ] <!-- id: t-20261001-02 --> Renew domain (deferred until: 2026-11-01; reason: waiting for budget)
```
Completed:
```
- [x] <!-- id: t-20261001-01 --> Book travel (completed: 2026-10-03)
```

## Rules

- IDs never change and are never reused. New ID: `t-` + date + two-digit ordinal, next free that day.
- Dates ISO `YYYY-MM-DD`.
- Recurring rules: `weekly <day>`, `monthly <day-of-month|1st|last>`, `every N days|weeks|months`. On completion compute the next due date from the due date (not the completion date) unless the user says "from completion".
- Archive Completed older than 90 days only when the user asks.
