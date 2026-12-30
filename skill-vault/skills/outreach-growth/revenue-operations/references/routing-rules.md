# Lead routing rules

Decision trees, assignment methods, territory and named-account routing, and speed-to-lead escalation.

## Principles

- Route to the most specific match first, then fall back to the general pool.
- Always define a fallback owner or queue; unassigned leads go cold.
- Respect capacity: skip reps who are out, at capacity or holding a full pipeline.
- Log every routing decision with the rule that fired, for audit and tuning.

## Decision tree template

```
New lead
|-- Named or target account?            yes -> account owner
|-- Likely large ACV (size + industry)?  yes -> enterprise AE team
|-- Product-led signup with team usage?  yes -> product-led sales specialist
|-- Matches a territory?                 yes -> territory owner
`-- Default: round-robin across available reps
    `-- nobody available: team queue with a 1-hour SLA
```

## Assignment methods

| Method | How it works | Best for |
|---|---|---|
| Round-robin | Even distribution across eligible reps | Similar territories and deal sizes |
| Territory | By geography, vertical or segment | Regional or industry teams |
| Named account | Named accounts go to named reps | Account-based motions |
| Skill-based | By product line, complexity or language | Diverse products, global teams |

### Round-robin rules

1. Distribute evenly across eligible reps.
2. Skip reps who are out, at capacity or carrying a full pipeline.
3. Optionally weight toward reps below quota attainment.
4. Reset distribution counters weekly or monthly.
5. Log every assignment.

A generic way to build it in any CRM workflow tool: a rotation counter (stored property or helper record) holds the next index; the workflow branches on the counter, sets the owner, increments it (reset at max) and creates the follow-up task with the SLA due time. Use the CRM's native rotation feature when it has one.

## Territory models

| Dimension | Example split |
|---|---|
| Company size | 1-50 inside sales; 51-500 mid-market AEs; 501-5000 enterprise AEs; 5000+ strategic team |
| Industry | Vertical specialists for 2-3 priority industries; general pool for the rest |
| Geography | Regions by state or country groups; international team for the rest |

Hybrid example:

```
Lead
|-- Company size > 1000?          yes -> enterprise team, then sub-route by geography
|-- Priority vertical?            yes -> vertical specialist
`-- Round-robin in the general pool, weighted by geography preference
```

## Named-account routing

1. Define the target account list (often 50-500 accounts) and assign one owner per account.
2. Match on email domain first; company-name fuzzy match second (needs manual review); IP-to-company resolution third, for anonymous visitors.
3. Send every contact from the same account to the same owner, notify the owner when a new contact appears, and track an account-level engagement score (sum of contacts).
4. Raise a "buying committee" alert when 3+ contacts from one account engage.

| Tier | Accounts | Routing | Response SLA |
|---|---|---|---|
| 1 | Top ~20 strategic | Named owner, instant alert | 1 hour |
| 2 | Top ~100 targets | Named owner, standard alert | 4 hours |
| 3 | Target size or industry match | Territory or round-robin | Same business day |

## Speed-to-lead

Response time is one of the strongest levers on lead conversion. Widely cited industry studies report that contact within about 5 minutes makes qualification many times more likely than contact after an hour, and that a lead not contacted within 24 hours is effectively cold. Measure your own curve rather than relying on the headline numbers.

### Escalation chain

1. Assign instantly via routing rules; push notification and email to the rep.
2. Create a task with a short SLA timer (for example 5 minutes for inbound demo requests).
3. No activity at 15 minutes: alert the backup rep.
4. No activity at 30 minutes: alert the manager.
5. No activity at 60 minutes: reassign through the rotation.

### What to measure weekly

- Average and median time to first contact (median is less skewed).
- Share of leads contacted within SLA (target 90% or more).
- Contact rate by hour of day (coverage gaps).
- Conversion by response-time bucket (proves the value of speed to the team).
