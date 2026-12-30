# Effectiveness verification

Plan the check before implementing the action, judge it on data collected after
implementation, and close only on an approved "effective" result.

## Two different questions

- **Implementation verification:** was the action done as planned (procedure
  revised and released, fixture installed and validated, configuration changed)?
- **Effectiveness validation:** did the problem stop recurring, and did related
  indicators move as expected? Closing at implementation without validation is a
  frequent audit finding.

## Plan contents (fixed before implementation)

```
CAPA: <ID>    Problem: <statement>    Root cause: <cause>    Action: <action>
Method: data trend | process audit | record review | test or inspection | interview and observation
Objective criteria: <measurable: rate, count, threshold, window>
Baseline: <pre-implementation value and period>
Sample or observation window: <size or period with rationale>
Data source and owner: <system, role>
Independent reviewer: <role not involved in the action>
Schedule: implementation complete <date>; window ends <date>; review <date>
Approval: CAPA owner and quality or compliance owner
```

## Methods

| Method | Best for | Evidence |
|---|---|---|
| Data trend | Quantifiable problems (defect rate, complaints, incidents) | Baseline vs post data, chart, statistics if sample allows |
| Process audit | Procedure compliance, systemic control failures | Checklist, interviews, records since implementation |
| Record review | Documentation completeness, traceability | Sample list, compliance results |
| Test or inspection | Product or system performance | Protocol, results against criteria |
| Interview and observation | Training and human-factors causes | Structured questions, observation notes |

Record-review sample sizes when no approved rule exists: population under 10, all;
10-50, ten; 51-100, fifteen; 101-500, twenty; above 500, twenty-five.

## Windows

Default observation windows to adapt in the procedure: critical or safety-related
CAPAs, about 30 to 90 days after implementation; major, about 60 to 180 days; minor,
about 90 days up to a year. For manufacturing, use at least the longer of about 90
days of production, three consecutive lots after a material change, or one full
audit cycle for system changes, whichever gives meaningful evidence. Information
security and privacy CAPAs often use the next control cycles (for example two
consecutive access-review cycles without exceptions).

## Criteria by issue type

| Issue | Typical criterion |
|---|---|
| Nonconformance | Zero recurrence of the failure mode in the window |
| Process deviation | Compliance rate at or above the approved threshold |
| Complaint trend | Reduction against baseline by the approved margin |
| Calibration or maintenance | Overdue rate below the approved threshold |
| Training | Competence demonstrated by every affected person |
| Documentation | Sampled records complete |
| Supplier | Incoming reject rate at or below the approved threshold |
| Access control | Leavers removed within target in every sampled cycle |

## Decision

```
Recurrence in the window?
├── Yes → INEFFECTIVE: reopen, contain, re-investigate
└── No  → All criteria met?
          ├── Yes → Related issues found? → open a new CAPA for them if needed; EFFECTIVE
          └── No  → Marginal miss on one criterion → extend the window or accept with
                    documented justification by an authorized approver
                    Significant gap → INEFFECTIVE
```

## Ineffective CAPA workflow

1. Reopen the CAPA (do not close it and open a new one for the same issue), contain
   again, notify the owner and management.
2. Re-evaluate: was the root cause right? If not, new analysis. If yes, was the
   action right? If not, new action. If yes, was implementation adequate? If not,
   re-implement. If yes, escalate as a systemic issue.
3. Escalate: a second ineffective attempt goes to management review; a
   safety-related recurrence escalates immediately; a pattern across CAPAs becomes a
   systemic CAPA.
4. Record the ineffective result, the re-investigation and the metric update.

## Closure checklist

- [ ] All actions implemented with evidence
- [ ] Window completed and data collected after the last implementation date
- [ ] All criteria met, no recurrence
- [ ] Linked changes completed (documents, training, validation, risk file, suppliers, systems)
- [ ] Independent reviewer and authorized approver signed

`scripts/check_capa.py` enforces the structural parts: closed CAPAs need implemented
actions and an approved "effective" result, and an effectiveness review dated on or
before the last implementation date blocks closure.
