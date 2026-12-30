# Threat model output template

Write the final file as `<repo-or-dir-name>-threat-model.md`. Keep it concise and reviewable: one or two evidence anchors per major claim, not every match. Never include secret values.

Before writing it, post the assumption check-in in chat:

- 3 to 6 bullets with the assumptions that most affect scope or ranking.
- 1 to 3 targeted questions (owner and environment, scale and users, deployment model, authentication and authorization, internet exposure, data sensitivity, multi-tenancy).
- Wait for the answer; if none comes, proceed and mark the conditional conclusions.

---

~~~markdown
# Threat model: <system name>

## Executive summary
One short paragraph: the top risk themes and the highest-risk areas.

## Scope and assumptions
- In scope: <paths>
- Out of scope: <items>
- Assumptions: <list; mark which the user confirmed>
- Open questions that would change the ranking: <list>

## System model
### Primary components
- <component>: <what it does> (evidence: `path/file.ext` `Symbol`)

### Data flows and trust boundaries
- Internet -> API server: <data types>; <channel>; <guarantees: auth, TLS, rate limit>; <validation>
- API server -> Database: ...

#### Diagram
```mermaid
flowchart LR
  U["Browser"] -->|HTTPS| API["API server"]
  API -->|SQL| DB["Database"]
  API -->|jobs| Q["Queue"]
  Q --> W["Worker"]
```

## Assets and security objectives
| Asset | Why it matters | Objective (C/I/A) |
|---|---|---|

## Attacker model
### Capabilities
### Non-capabilities

## Entry points and attack surfaces
| Surface | How reached | Trust boundary | Notes | Evidence (path / symbol) |
|---|---|---|---|---|

## Top abuse paths
1. Goal: <attacker goal>. Steps: 1) ... 2) ... 3) ... Impact: <impact>.

## Attack trees
### Goal: <root goal>
```mermaid
flowchart TD
  G["OR: Take over a user account"] --> S1["OR: Steal credentials"]
  G --> S2["AND: Abuse account recovery"]
  S1 --> A1["Credential stuffing (cost low, skill low, detection high)"]
  S2 --> A2["Collect personal data (cost free, skill low)"]
  S2 --> A3["Social-engineer support (cost free, skill medium)"]
```
- Cheapest path: <leaves> (cost <n>, max difficulty <level>)
- Critical nodes: <node>: on <k> of <n> paths
- Mitigation priority: <mitigation> blocks <k> of <n> paths

## Threat model table
| Threat ID | Threat source | Prerequisites | Threat action | Impact | Impacted assets | Existing controls (evidence) | Gaps | Recommended mitigations | Detection ideas | Likelihood | Impact severity | Priority |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TM-001 | ... | 1-2 sentences | ... | ... | ... | ... | ... | concrete | ... | low/medium/high | low/medium/high | critical/high/medium/low |

## Criticality calibration
- critical: <definition for this repo>; examples: ...
- high: ...
- medium: ...
- low: ...

## Security requirements and mitigation tracking
| Requirement | Threat IDs | Control (location and type) | Owner | Status | Residual risk |
|---|---|---|---|---|---|
| SR-01 | TM-001, TM-004 | Require an authorization check for invoice export in `BillingService.export` | <owner> | proposed / in progress / done / accepted | <what remains> |

## Accepted risks and non-issues
Omit when empty. Each entry needs a named owner; anything an unprivileged attacker can reach belongs in the threat table instead.
| ID | Behaviour (evidence) | Why accepted | Who can trigger | Residual impact | Operator mitigation | Review trigger | Accepted by |
|---|---|---|---|---|---|---|---|
| AR-01 | ... | ... | role or permission | ... | ... | ... | <owner, date> |

## Focus paths for security review
| Path | Why it matters | Related threat IDs |
|---|---|---|

## Quality check
- [ ] All discovered entry points covered
- [ ] Each trust boundary represented in threats
- [ ] Each DFD element had every applicable STRIDE category considered
- [ ] Runtime vs CI/dev vs tests separated
- [ ] User clarifications (or explicit non-responses) reflected
- [ ] Assumptions and open questions explicit
- [ ] Every high and critical threat has a located mitigation, an owner and a residual-risk note
- [ ] Accepted risks (if any) have owner, gating permission and review trigger
~~~

---

## Field rules

- Threat IDs are stable across revisions: `TM-001`, `TM-002`, ... Never renumber; retire an ID instead.
- Priority is one of critical, high, medium, low. Likelihood and impact are low, medium, high, each with a one to two sentence justification in the table or below it.
- Prerequisites stay at one to two sentences. Recommended mitigations are concrete enough to implement.
- Accepted-risk IDs `AR-01`, ... are stable like threat IDs; the ledger of invariants and assumptions, when built, goes in an appendix.
- Requirement IDs `SR-01`, ... link back to threat IDs; status moves proposed -> in progress -> done, or accepted (risk accepted, with who accepted it and why).
