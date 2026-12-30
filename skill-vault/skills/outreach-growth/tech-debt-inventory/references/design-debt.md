# Design and accessibility debt lane

Deferred Minor and Note findings from design critique or accessibility review are debt too. They vanish because nobody reopens the report. Keep them in a living register next to the code debt inventory.

## What belongs in the register
- Minor and Note findings that will NOT be fixed this round, from design critique, accessibility review, pre-ship checks or the user.
- Never Critical or Major findings: those block and get fixed, escalated or marked blocking, not tracked as debt.
- Not every observation: only specific, actionable items that affect named users. Pure "consider X someday" stays in the review report.

## Register format
Store it in the project's design state or notes file (one register per project, persistent across iterations).

| ID | Date | Source | Severity | What | Who is affected | Suggested fix | Status | Notes |
|---|---|---|---|---|---|---|---|---|
| DD-001 | YYYY-MM-DD | design review | Minor | Settings form shows 12 fields at once | Users with cognitive load limits | Progressive disclosure by section | Open | Deferred: one-time flow |

- ID: sequential `DD-NNN`, never reused. Date: when recorded.
- What: concrete ("12 fields at once"), not "needs improvement".
- Who is affected: mandatory. A persona or user group (screen reader users, low vision, colour vision deficiency, keyboard-only, all users). An entry that cannot name who pays for it is not debt, drop it.
- Status: `Open`, `Resolved` (note the iteration), `Accepted` (needs rationale), `Escalated`.
- Summary line above the table: `Items: N | Escalated: N | Oldest: YYYY-MM-DD`.
- Never delete resolved rows: they are history.

## Process
1. Capture: after each review, add every deferred Minor or Note item with all fields filled. Items fixed now do not go in.
2. Review before each new iteration or planning round: list open items by severity, oldest first, accessibility items called out separately with the most affected group. Ask which items enter the plan; selected ones become plan tasks.
3. Escalate Minor to Major when: open for 3 or more iterations, several items hit the same persona or screen, a new use case raises the impact, a stakeholder raises it independently, or two Minor items together form a Major gap. Mark `Escalated`, note why, flag it in the summary.
4. Resolve: set `Resolved`, note where and when it was fixed.
5. Accept: confirm with the user first ("this affects <group>, accept?"), write their rationale in Notes. Accessibility debt is never accepted silently: the user must acknowledge it explicitly.

## Closing a cycle
Carry still-open items forward in the hand-off notes, with artifact paths, so the next owner can resume without guessing. A review that defers findings without registering them failed.

## Pitfalls
- Deferring the same item 3 times is avoidance, escalate it.
- Tracking only code debt: user-facing compromises compound the same way.
- Register entries without "who is affected": impossible to rank.
