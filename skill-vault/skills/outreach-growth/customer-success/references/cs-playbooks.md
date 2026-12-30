# Customer success playbooks

Intervention by risk tier, onboarding, renewal, expansion and escalation. Every step that sends a message, books a meeting, changes pricing, offers a concession or commits money is a draft for a human to approve.

## Engagement model by segment

Confirm the user's real tiering; this split is a common default, not a rule.

| Segment | Coverage | Touch cadence | QBR | Health review |
|---|---|---|---|---|
| Enterprise / strategic | Named CSM, high touch | Weekly to bi-weekly | Quarterly | Weekly |
| Mid-market | Pooled or named CSM | Bi-weekly to monthly | Semi-annual | Bi-weekly |
| SMB / long tail / PLG | Tech touch: in-app nudges, lifecycle email | Quarterly or automated | Annual | Monthly |

## Leading churn indicators to ask about

Ask which of these the user can see; never assume one applies.
- Declining login or session frequency
- Drop in core-feature usage or active seats
- Rising ticket volume or escalation velocity
- Champion or sponsor turnover
- Missed or declined QBR invitations, meeting cancellations, slower replies
- Late invoice payment
- Competitor mentions in calls or tickets
- Budget cut or pricing objections

## Risk tier playbooks

### Critical (risk 80-100): act within 48 hours

1. **Internal escalation (day 0).** Brief CS leadership and the account owner: signals, ARR at risk, renewal date. Fast-track open support issues.
2. **Customer contact (day 1-2).** Request an executive-to-executive call. Frame it around understanding their challenges, not defending the product; capture the real objections.
3. **Save plan (day 2-3).** Value milestones tied to their business outcomes, with owners, dates and measurable criteria. Any concession (pricing, credits, roadmap commitment, contract change) is listed as an option for human approval.
4. **Rescue team (day 3-5).** CSM + solutions engineer + support lead; 15-minute daily internal stand-up; technical health check.
5. **Execute (week 2-4).** Weekly customer check-ins against milestones. If a competitor is involved, prepare a defence built on confirmed facts.
6. **Assess (week 4).** Improving: move to the high-risk cadence. Not improving: escalate to the executive owner of the relationship.

Success: risk score below 60 within 30 days and the customer confirms continued partnership intent.

### High (60-79): act within 1 week

1. Root cause (day 1-3): which dimensions drive the score; ticket history; 90-day usage trend.
2. CSM outreach (day 3-5): a dedicated call, not a routine check-in. Open with what you noticed and ask; collect the top 3 concerns.
3. 30-day recovery plan (day 5-7): weekly measurable checkpoints, one action per concern, shared with the customer for mutual commitment.
4. Re-engage the executive sponsor (week 2): align on outcomes; confirm sponsorship and any organisational change.
5. Support fast-track (ongoing): named support contact, weekly status on open issues.
6. Review (week 3-4): adjust; if the score reaches Critical, switch playbooks.

Success: risk below 40 within 30 days, no new warning signals.

### Medium (40-59): act within 2 weeks

1. Data review (day 1-5): dimensions pulling the score down, recent ticket sentiment, known product issues.
2. Value check-in (week 1-2): positioned as routine; propose training on under-used features.
3. Value reinforcement (week 2-3): ROI summary from confirmed figures, relevant releases, community resources.
4. Monitor bi-weekly; if declining, move to the high-risk playbook.

Success: score stabilises above 50 or improves; no escalation to High.

### Low (0-39): standard cadence

Keep the segment cadence, share product updates, watch for expansion signals (usage near limits, new use cases), start renewal preparation 120 days out.

## Onboarding (90 days)

| Phase | Days | Key activities | Gate |
|---|---|---|---|
| Welcome and setup | 1-14 | Kickoff, success plan draft, technical setup, admin and core user training | Core team trained |
| Activation | 15-30 | Login check, laggard follow-up, first business outcome, 30-day review | Time to first value under 30 days |
| Adoption | 31-60 | More features, integrations, usage benchmarking | Key workflows live |
| Optimisation | 61-90 | Advanced use cases, ROI measurement, 90-day executive review | Handoff to steady state at Yellow or better |

Full checklist: [../assets/onboarding_checklist_template.md](../assets/onboarding_checklist_template.md).

## Renewal readiness

| Days before renewal | Actions |
|---|---|
| 120 | Review contract terms; current health and trajectory; open issues; internal renewal strategy |
| 90 | Schedule the renewal conversation; value-delivered summary from confirmed data; draft proposal; if at risk, start the risk playbook |
| 60 | Present the proposal; collect concerns; escalate blockers. Terms and pricing changes need human sign-off |
| 30 | Finalise terms and signatures (human-owned); plan post-renewal actions |
| After | Update records, refreshed success plan, next QBR, expansion review |

Renewal readiness checklist (all must be true or listed as a gap):
- [ ] Value documented with confirmed figures and shared
- [ ] Executive sponsor aligned
- [ ] Open issues resolved or a dated plan exists
- [ ] Pricing and terms prepared for the account or deal owner's approval
- [ ] Expansion proposal prepared if the account is health-ready
- [ ] Churn risk tier and health classification computed from complete data

## Expansion

| Signal | Type | Priority |
|---|---|---|
| Seat utilisation above 90% | Seats | High |
| Requests for higher-tier features | Tier upsell | High |
| Customer cites a competitor for a missing capability | Cross-sell | High |
| New department inquiries | Department expansion | Medium |
| High adoption of current modules | Module cross-sell | Medium |

Conversation frame:
1. Discovery: tie an observed usage pattern to a related business outcome.
2. Value framing: cite only outcomes the user can verify; no invented peer statistics.
3. Proposal: what the expansion looks like based on current usage.
4. Stakeholders: involve the economic buyer early; the champion advocates, the budget holder decides.
5. Close: hand commercial negotiation to the account or deal owner.

Do not pitch expansion to a Red account; fix health first. Adopted modules with usage under 30% need enablement, not a sales motion.

## Escalation matrix

| Trigger | Escalate to | Response time |
|---|---|---|
| Health score drops to Red | CS leadership | 24 hours |
| Executive sponsor leaves | CS lead + account owner | 48 hours |
| Critical bug affecting the customer | Engineering lead + CS leadership | 4 hours |
| Competitor evaluation mentioned | CS + sales leadership | 24 hours |
| Renewal at risk within 60 days | Revenue leadership | 24 hours |
| Legal action threatened | Legal + CS leadership | Immediate |

Internal escalation note:

```
Subject: [ESCALATION] {account} - {brief description}
Account: {name}, {segment}, ARR {amount}
Health: {score} ({classification}, trend {trend}) | Churn risk: {score} ({tier})
Renewal date: {date} ({days} days)
Issue: {2-3 sentences, facts only}
Warning signals: {list from the analyzer}
Data gaps: {missing_fields or "none"}
Recommended action: {specific next step}
Decision needed from: {name or role} by {date}
Urgency: {critical | high | medium}
```

## Retention and win-back email

Retention emails (upgrade, review ask, proactive support offer, usage report, NPS survey, referral, renewal reminder) and win-back emails (expired trial, cancelled customer) are designed in the lifecycle-messaging method. Hand over the segment, trigger and goal from this analysis; do not design the flow here.
