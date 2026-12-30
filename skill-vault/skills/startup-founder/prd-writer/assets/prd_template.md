# PRD: <Product or feature name>

Version: 0.1 | Status: DRAFT (requirements only; implementation planning pending) | Owner: <role> | Date: <date>

## 1. Problem
<2-3 sentences: who has what problem, and what does leaving it unsolved cost?>

### Evidence
- <User quote, ticket, metric or observation, with source and date>
- <or: "Assumption, needs validation via user research | analytics | prototype">

### Baseline and alternatives
- Do nothing: <what happens if we build nothing>
- Today's alternatives and why they fail: <workaround, competitor, manual process>

## 2. Users
- Primary: <specific role, context, trigger that creates the need>
- Job to be done: When <situation>, I want to <motivation>, so I can <outcome>.
- Not for: <who is explicitly excluded>

## 3. Hypothesis
We believe <capability> will <solve problem> for <users>. We will know we are right when <measurable outcome>.
Feasibility: HIGH | MEDIUM | LOW because <reason>.

## 4. Success metrics
| Metric | Baseline | Target | How measured | Instrumented? |
|---|---|---|---|---|
| <primary> | <number or "not provided"> | <number> | <method, source> | yes / no / verify |
| <guardrail> | | | | |

Decision rule: iterate if <condition>; roll back if <condition>; move on if <condition>.

## 5. Scope
MVP: <the minimum needed to test the hypothesis>

| Priority | Capability | Rationale |
|---|---|---|
| Must | | |
| Should | | |
| Could | | |
| Won't (v1) | | why deferred |

Out of scope:
- <item>: <why>

## 6. Requirements
| ID | Type | Requirement | Business goal | Acceptance test |
|---|---|---|---|---|
| FR-001 | functional | | | |
| NFR-001 | non-functional (performance, security, accessibility) | | | |
| CON-001 | constraint (regulatory, budget, timeline) | | | |

## 7. User stories
### US-001 <title>
As a <persona>, I want <capability>, so that <outcome>.
Requirement ids: FR-001
Acceptance criteria (at least 3: success, failure, edge):
- Given <context>, when <action>, then <result>.
- Given <error condition>, when <action>, then <result>.
- Given <edge case>, when <action>, then <result>.

## 8. Edge cases and expected behavior
| Scenario | Expected behavior |
|---|---|
| | |

## 9. Eval specification (only for probabilistic or AI features)
- Golden set: <source, size, how labeled>
- Rubric: <dimensions and pass thresholds>
- Guardrails: <unacceptable outputs, latency and cost limits, SLO thresholds>
Written here before building; "looked fine in a demo" is not a launch criterion.

## 10. Rollout
- Stages: <flag stages, percentage ramp, test design if comparing against an alternative>
- Rollback criteria and monitoring checkpoints: <metric, threshold, who watches>

## 11. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|

## 12. Open questions
- [ ] <question that could change scope>: owner, cheapest way to answer

## 13. Decision log
| Decision | Choice | Alternatives | Rationale |
|---|---|---|---|

## 14. Delivery milestones
Business outcomes, not engineering tasks. Status: pending | in-progress | complete.
| # | Milestone | User-visible outcome | Status | Parallel | Depends | Plan |
|---|---|---|---|---|---|---|
| 1 | | | pending | - | - | - |
| 2 | | | pending | - | 1 | - |

## 15. Required-section checklist
- [ ] Problem with evidence or flagged assumption
- [ ] Specific user and non-users
- [ ] Hypothesis and success metric with baseline, target, method
- [ ] Goals, MVP and explicit out-of-scope
- [ ] Uniquely identified requirements, each traced to a goal and a test
- [ ] Stories with at least 3 acceptance criteria each
- [ ] Alternatives and do-nothing baseline
- [ ] Open questions and risks
- [ ] No implementation detail (files, libraries, task breakdown)

## Changelog
| Version | Date | Change |
|---|---|---|
| 0.1 | <date> | Initial draft |
