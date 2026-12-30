# Postmortem guide

A postmortem turns a resolved incident into durable learning: what happened, why the system allowed it, and owned changes that make a repeat less likely, faster to detect, or less damaging.

## When to write one

- SEV1 or SEV2 incidents
- Customer-facing outages longer than 15 minutes
- Data loss or security incidents
- Near misses that could have been severe
- Novel failure modes
- Incidents that needed unusual intervention

Small incidents get the short template; they reveal patterns when reviewed together.

## Cadence

| When | What |
|---|---|
| Day 0 | Incident resolved; preserve evidence (alerts, deploy log, chat export, dashboards) |
| Day 1-2 | Draft the document |
| Day 3-5 | Review meeting |
| Day 5-7 | Finalize; create tickets for every action |
| Week 2 onward | Complete actions; update runbooks |
| Quarterly | Review patterns across incidents |

Start immediately; memory fades fast.

## Blameless

| Blame-focused | Blameless |
|---|---|
| "Who caused this?" | "What conditions allowed this?" |
| "Someone made a mistake" | "The system allowed this mistake" |
| Punish individuals | Improve systems |
| Hide information | Share learnings |

Write roles, not names, wherever a sentence describes an action that went wrong. "Human error" is never a root cause; ask why the system made the error easy and the consequence large.

## Timeline

- UTC timestamps, one event per row, each with a source (alert id, deploy log line, chat message, dashboard).
- Include decisions and their reasons, not only actions.
- Mark the moments that define the metrics: cause introduced, first signal, acknowledgement, mitigation, recovery.

## 5 whys with evidence

Each "why" carries an answer and an evidence line. Stop when you reach a systemic cause the organization can change (missing test, missing alert, unclear ownership, unsafe default), not at a person.

Example (generic):

1. Why did requests fail? Database connections were exhausted. Evidence: connection count at the 100/100 limit, 500 pending requests on the pool dashboard.
2. Why were connections exhausted? Each request opened a new connection instead of using the pool. Evidence: the diff replaced the pooled data source with a direct connection call.
3. Why did the code bypass the pool? A refactor changed the connection acquisition while fixing an unrelated bug. Evidence: the PR that shipped in the deploy before the alert.
4. Why was this not caught in review? The review focused on the functional change. Evidence: review comments discuss only business logic.
5. Why is there no safety net? No test covers connection-pool behavior and the pattern is undocumented. Evidence: no test touches connection handling; no doc page on it.

Root causes: missing infrastructure-behavior test (primary), undocumented connection pattern (secondary). Contributing factors: staging traffic too low to expose it, connection alert threshold too high.

## Improvements by type

| Root cause or factor | Improvement | Type |
|---|---|---|
| Missing test | add a connection-pool behavior test | Prevention |
| Missing docs | document the connection pattern | Prevention |
| Review gap | add infrastructure changes to the review checklist | Detection |
| No canary | canary deployments with automatic rollback | Mitigation |
| High alert threshold | lower the connection alert threshold | Detection |

At least one action should improve detection or mitigation; prevention alone assumes you found every cause.

## Action items

- Specific and achievable (not "improve monitoring"), scoped to what can be done.
- Each has a priority, a named owner, a due date and a ticket in the tracker.
- Actions that change an operational procedure name the runbook they update; update it when the action closes.
- Review open actions until closed; an untracked action is forgotten.

## Prose rules

- Keep: incident sequence, evidence, the causal chain, impact, prevention.
- Remove: repeated persuasion, implementation detail that does not establish causality, blame, adjectives.
- Exact times and exact error text beat summaries. Include graphs where they are the evidence.
- The summary leads with facts and numbers.

## Review meeting (60 minutes)

| Minutes | Part |
|---|---|
| 5 | Opening: restate blameless norms |
| 15 | Timeline review: walk through events, find gaps |
| 20 | Analysis: what failed, why, what conditions allowed it, what would have prevented it |
| 15 | Actions: brainstorm, prioritize by impact and effort, assign owners and dates |
| 5 | Closing: key learnings, confirm owners, schedule follow-up |

Facilitation: keep to the agenda, redirect blame to systems, invite quiet participants, record dissenting views, time-box tangents.

## Anti-patterns

| Anti-pattern | Problem | Better |
|---|---|---|
| Blame game | shuts down learning | focus on systems |
| Shallow analysis | stops at the first cause | ask why until the cause is systemic |
| No action items | nothing changes | concrete next steps with owners |
| Unrealistic actions | never completed | scope to achievable tasks |
| No follow-up | actions forgotten | track to closure |
| Skipping small incidents | patterns stay hidden | short template |
