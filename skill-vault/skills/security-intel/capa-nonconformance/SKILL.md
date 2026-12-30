---
name: capa-nonconformance
description: "Quality nonconformance, complaint or audit finding (not code bugs): containment, root cause method choice (5 Whys, fishbone, 8D, FTA), corrective/preventive action, effectiveness check, CAPA aging. TR: uygunsuzluk, NCR, düzeltici faaliyet, önleyici faaliyet."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# CAPA and nonconformance

Take one nonconformity, complaint, audit finding or trend signal from containment through root cause, corrective and preventive action, and an effectiveness check, and keep the CAPA register's closure gates and aging honest.

## When to use

- A nonconforming product, process, record or control (NCR) needs containment and a disposition.
- A complaint, internal or external audit finding, regulator observation, supplier issue or trend signal needs a decision on whether to open a CAPA.
- A CAPA needs a root-cause method, an action plan, an effectiveness plan, or a closure review.
- Management review needs CAPA aging, overdue items and effectiveness results.
- Information-security, AI or privacy nonconformities that the management system routes into corrective action.

## When not to use

- Software defects and failing tests: use the debugging skills; this skill covers management-system nonconformities.
- Deciding whether an incident must be reported to an authority and by when: `incident-reporting-obligations`.
- Raising audit findings: the `compliance-auditor` recipe; building the program: `compliance-program`.
- Ongoing supplier performance and escalation beyond one corrective action request: `vendor-risk-review`.

## Steps

1. **Record the event factually.** What, where, when, how much, which requirement, which product, lot, serial, system or service; who found it; evidence IDs. For an audit finding, copy its Requirement, Evidence and Gap into `source_finding`. Use `assets/templates/ncr-record-template.md` for product or process nonconformities.
   **Gate:** problem statement contains facts only, no cause and no blame.

2. **Contain before investigating.** Quarantine or hold affected items, stop shipment, disable access, or apply a workaround; then check the extent: same supplier shipment, same run, same period, other sites or systems, already shipped or released. Record containment evidence.
   **Gate:** containment covers the full suspected extent.

3. **Assess risk and decide on CAPA.** Record impact on affected people (patients, users, data subjects, customers), on product, process or system, and the reportability question for the authorized owner (deadlines from `incident-reporting-obligations`). Open a CAPA when the trigger table in `references/ncr-and-spc.md` says so; otherwise document why not. If the event recurs after a closed CAPA, **reopen that CAPA** instead of opening a new one.
   **Gate:** decision, rationale and owner recorded and approved.

4. **Disposition the nonconforming output** in the order: safety or regulatory impact, customer requirement, functional impact, reworkability, supplier accountability. Use-as-is and repair need documented justification and, where required, customer approval.
   **Gate:** disposition approved by the named authority; reworked items re-verified.

5. **Choose the root-cause method** from the problem's shape (`references/rca-methods.md`):
   ```
   Proactive, no failure yet → FMEA
   Safety-critical or system reliability → fault tree
   Human performance suspected → human factors analysis
   Recurring or customer-visible → 8D
   3+ plausible cause categories → fishbone, then 5 Whys on likely branches
   Single linear chain → 5 Whys
   ```
   Verify every causal step with evidence. Review systemic extent: similar products, processes, sites or systems.
   **Gate:** the root cause passes the validation checklist (evidenced, controllable, explains all symptoms, removal prevents recurrence).

6. **Plan actions against the verified cause.**
   | Type | Purpose |
   |---|---|
   | Containment | Stop the immediate impact |
   | Correction | Fix this occurrence |
   | Corrective action | Remove the root cause |
   | Preventive action | Prevent the same cause elsewhere or a potential nonconformity |

   Each action is specific and measurable, with owner, due date, evidence of completion, and links to change control (documents, training, validation, risk file, suppliers, systems). Prefer design, process or control changes over retraining.
   **Gate:** actions approved; change-control references recorded.

7. **Fix the effectiveness plan before implementation** (`references/effectiveness-verification.md`): method, objective criteria, baseline, window, data source, independent reviewer. Implementation verification and effectiveness validation are separate.
   **Gate:** plan approved before the first action is implemented.

8. **Run the structural checks** on the CAPA register (copy `assets/templates/capa-register-template.json` outside the skill first):
   ```bash
   python3 scripts/check_capa.py register.json --output capa-check.json
   python3 scripts/capa_tracker.py register.json --as-of 2026-09-30 --output capa-aging.json
   ```
   `check_capa.py` blocks closure with unimplemented actions, without an approved `effective` result, or with an effectiveness review dated on or before the last implementation; it flags human-error root causes, training-only actions, root causes that restate the problem, unmeasurable criteria and new CAPAs for recurrences of closed ones as `review` findings. `capa_tracker.py` reports aging buckets (0-30, 31-60, 61-90, 91-120, over 120 days), overdue items, stalled effectiveness checks and program metrics against a fixed reference date.
   **Gate:** no blocker remains for a CAPA proposed for closure.

9. **Judge effectiveness and close or reopen.** Recurrence in the window means ineffective: reopen, contain, re-investigate. All criteria met with no recurrence: the authorized approver closes the CAPA with a closure summary. A marginal miss: extend the window or accept with documented justification.
   **Gate:** closure approved by the named authority, not by the script.

10. **Report to management review:** open CAPAs by severity and age, overdue items with owners, effectiveness results, recurrences and source trends; escalate CAPAs past the escalation threshold with a dated plan.

## Verification

- `python3 -m unittest discover -s tests -v` passes from the skill folder.
- `check_capa.py` returns no `CLOSURE_BLOCKED`, `REOPEN_REQUIRED` or `EFFECTIVENESS_BEFORE_IMPLEMENTATION` for any CAPA proposed for closure, and each `review` flag has a recorded answer.
- The effectiveness data post-dates the last implementation and meets the criteria fixed in the plan.
- The closure record names the approver; the capa tracker shows the CAPA out of the open buckets.

## Pitfalls

- **Human error as root cause.** Ask why the process or system allowed the error.
- **Retraining as the fix.** Training alone is the weakest action; pair it with a process, design or control change.
- **Symptom fixes.** If the root cause is the problem reworded, the investigation stopped early.
- **Closing at implementation.** "Procedure updated" is implementation evidence, not effectiveness.
- **New CAPA for the same recurrence.** Reopen the original and re-investigate; a new number hides the failed action.
- **Investigating before containing.** Containment and extent come first.
- **Tampering.** Adjusting a stable process for common-cause variation increases variation; act on confirmed special-cause signals only.
- **Priority labels instead of risk.** Severity must come from impact and reportability review, not from a default label.
- **Legacy citations.** Use current ISO 13485 clause numbers under the FDA QMSR; old QSR section numbers are historical.

## Requirements

- Python 3.11 or newer, standard library only; no network access or credentials.

## References

- `references/rca-methods.md`: method selection, 5 Whys, fishbone, fault tree, human factors, 8D, red flags.
- `references/effectiveness-verification.md`: planning, methods, windows, criteria, decision tree, ineffective workflow.
- `references/ncr-and-spc.md`: NCR lifecycle, disposition, CAPA triggers, SPC charts and run rules, escalation.
- `references/domain-notes.md`: corrective-action anchors per management system, finding severity to CAPA depth.
- `assets/templates/capa-register-template.json`, `assets/templates/ncr-record-template.md`, `assets/templates/procedures/capa-procedure-template.md`.
