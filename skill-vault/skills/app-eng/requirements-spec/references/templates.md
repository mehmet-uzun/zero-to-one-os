# Templates

## Quick Capture

```
Goal: <one observable outcome sentence>
In scope: <behaviors this change delivers>
Out of scope: <tempting adjacent work excluded>
Assumptions: <unproven claims, including unconfirmed business constraints>

REQ-001: <atomic requirement with MUST / SHOULD / MAY>

AC-001 (REQ-001): <observable behavior>
- Statement: WHEN <event> THEN the <system> SHALL <response>
- Scenario: <starting condition>
- Trigger: <single action>
- Expected: <observable result>
- Must not: <prohibited side effect, if meaningful>
- Verification: <method and intended evidence>
- Priority: Required | Important | Optional

Blocking questions: <none, or at most 3>
```

## Full Brief

```markdown
# Requirements: <change name>

**Status:** Draft | Approved | Implemented | Verified
**Revision:** <number>
**Prepared for:** <user, team or agent, when known>
**Approval required before risky work:** Yes | No (<reason>)

## Revision log
| Rev | Date | Changed criteria | Reason |
|---|---|---|---|
| 1 | <date> | none | Initial draft |

## Goal
<One observable outcome sentence.>

## Scope
**In scope**
- <behavior included>

**Out of scope**
- <adjacent work excluded>

## Context
**Discovered facts** (technical, verified from repository or artifact)
- <how the system behaves today, conventions, contracts>

**Product and business constraints** (supplied by user or product artifact, never inferred from code)
- <rule, obligation, SLA, retention, priority, target user, or "none supplied yet">

**Assumptions**
- <unverified claim to confirm>

**Dependencies and constraints**
- <external service, convention, compatibility duty, environment limit>

## Risk review
| Risk area | Applies? | Required handling |
|---|---|---|
| Security/privacy | Yes/No | <redaction, authorization, review> |
| Persistent data/migration | Yes/No | <compatibility, backup, rollback> |
| External effects/cost | Yes/No | <sandbox, test environment, authorization> |
| Compatibility/API | Yes/No | <contract to preserve or version> |
| UX/accessibility | Yes/No | <manual or automated evidence> |

## Requirements
- REQ-001: <system MUST ...>

## Acceptance criteria
### AC-001 (REQ-001): <observable behavior>
- **Statement:** WHEN ... THEN the system SHALL ...
- **Scenario:** <starting condition>
- **Trigger:** <single action>
- **Expected:** <observable result>
- **Must not:** <prohibited side effect, if applicable>
- **Verification:** <method and evidence>
- **Environment/safety:** <constraints, if applicable>
- **Priority:** Required | Important | Optional

## Blocking decisions
- [ ] <only decisions that prevent safe or correct progress>

## Clarifications
### Session YYYY-MM-DD
- Q: <question> -> A: <answer>

## Verification plan
| Criterion | Evidence | Status |
|---|---|---|
| AC-001 | <test, check or review> | Pending |
```

Omit empty sections for Quick Capture. Remove a section that does not apply instead of writing "N/A" (exception: Out of scope is always kept).

## Blocking question format (max 3, asked together)

```
### Q1: <topic>
Context: <quote the spec line that is unclear>
Question: <full interrogative ending with ?>
Why it matters: <one plain sentence: the stake for acceptance or shipping>
Recommended: Option A, <one-line reason>

| Option | Answer | Implication |
|---|---|---|
| A | <answer> | <what it means for the feature> |
| B | <answer> | <what it means> |
| Custom | your own answer | <how to give it> |
```

Reply format the user can use: "Q1: A, Q2: Custom <text>, Q3: B". Never ask an open-ended question without options and a recommendation.

## Stop-and-ask rules during implementation

Stop and ask when: the work needs something the spec excludes; more than about 30 percent of a requirement's behavior is undetermined; an existing API contract, schema or public interface would break; authentication, authorization, encryption or personal data is touched; a stated performance target cannot be measured; another team's dependency is unconfirmed. Continue on your own when the spec is clear for the current task, the change is internal, and the choice is reversible.

Escalation shape: Blocked on (REQ/AC id), Question (specific and answerable), Options with pros and cons, My recommendation, Impact of waiting.

## Pass/fail examples

Failing criterion: "The export works correctly and is secure." No scenario, trigger, observable result, prohibited effect or verification.

Passing criterion: scenario, trigger, concrete columns, a prohibited side effect, a named verification method; two people would agree whether it was met.

Failing context entry: "Discovered facts: free tier is limited to 100 exports per month." A tier limit is a business rule; it belongs under Product and business constraints (supplied) or Assumptions.
