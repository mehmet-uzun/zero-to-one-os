# Postmortem: <short, specific incident title>

| Field | Value |
|---|---|
| Date of incident | <YYYY-MM-DD> |
| Authors | <names or roles> |
| Status | Draft / In review / Final |
| Severity | <SEV level> |
| Duration | <start to resolution, minutes> |
| Detection delay | <cause to first alert, minutes> |
| Related runbooks | <links; update them from the action items> |

## Summary

<Three to five sentences: what failed, who was affected and how much, the root cause in one clause, how it was resolved. Facts and numbers, no adjectives.>

## Impact

- **Users or customers:** <count or share, and what they could not do>
- **Duration of impact:** <minutes>
- **Business:** <failed transactions, support tickets, SLA credits; "none known" if none>
- **Data:** <data loss or exposure; "none" only if verified>

## Timeline (UTC)

Every entry has a timestamp and a source.

| Time | Event | Source |
|---|---|---|
| <HH:MM> | <deploy, alert, acknowledgement, decision, action, recovery> | <alert id, deploy log, chat message, dashboard> |

## Root cause analysis

### What happened

<The mechanism in present tense: the condition, the trigger, and how it produced the failure.>

### 5 whys

1. **Why <did the user-visible failure happen>?**
   Answer: <...>
   Evidence: <metric, log line, diff, PR, ticket>
2. **Why <...>?**
   Answer: <...>
   Evidence: <...>
3. **Why <...>?**
   Answer: <...>
   Evidence: <...>
4. **Why <...>?**
   Answer: <...>
   Evidence: <...>
5. **Why <...>?**
   Answer: <a systemic cause the organization can change>
   Evidence: <...>

### Root causes and contributing factors

- **Root cause:** <the systemic condition; never "human error">
- **Contributing factors:** <conditions that made it worse or slower to detect>

## Detection

- **What worked:** <...>
- **What did not:** <...>
- **Detection gap:** <time from cause to first signal, and the signal that would have caught it sooner>

## Response

- **What worked:** <...>
- **What could be improved:** <...>

## Where we got lucky

- <conditions that limited the damage and will not hold next time>

## Action items

| Priority | Action | Type | Owner | Due | Ticket |
|---|---|---|---|---|---|
| P0 | <specific, achievable change> | Prevention / Detection / Mitigation | <named person> | <YYYY-MM-DD> | <id> |

Every action has a named owner, a due date and a ticket. At least one action improves detection or mitigation, not only prevention. Actions that change an operational procedure name the runbook they update.

## Supporting material

- <dashboard snapshots, graphs, related incidents and their postmortems>
