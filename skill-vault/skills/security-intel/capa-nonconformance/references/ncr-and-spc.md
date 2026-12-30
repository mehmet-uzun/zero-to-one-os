# Nonconformance handling and statistical signals

## NCR lifecycle

1. **Identify:** who found it, where (incoming, in-process, final, field, audit,
   system), which requirement was violated, quantity, lot or serial traceability.
   Physically segregate or electronically hold nonconforming product immediately.
2. **Document:** NCR number, item and revision, order references, the exact
   requirement, measured values against tolerance, photographs, inspector.
3. **Contain and scope:** before root cause, check other lots from the same supplier
   shipment, other units from the same run, inventory and work in progress from the
   same period, and shipped product. Containment of shipped product reaches the
   customer's stock and, where needed, their customers; safety-related cases need
   immediate customer notification.
4. **Disposition** through the material review board or equivalent authority (see
   `assets/templates/ncr-record-template.md` for the ordered decision path):
   use-as-is (justified concession, customer approval where required), rework (to
   full conformance, re-inspected), repair (accepted permanent deviation, usually
   with customer concession), return to vendor (with a supplier corrective action
   request), scrap (authorized, traceable, witnessed for safety-critical or
   serialized parts). "We need the parts" is not a justification.
5. **Decide on CAPA:** not every NCR needs one. Open or link a CAPA for repeat
   failure modes (for example three or more in the look-back window), complaints and
   field failures, external audit findings, trend signals, and anything with safety,
   data-protection or regulatory impact. Over-initiating dilutes resources;
   under-initiating creates findings.

## CAPA necessity by trigger

| Trigger | CAPA |
|---|---|
| Complaint with safety impact | Required |
| Complaint, quality only | Evaluate by severity and frequency |
| Internal audit finding, Major | Required |
| Internal audit finding, Minor | Recommended; required when repeated |
| External audit or regulator finding | Required for Major and Minor |
| Nonconformance, recurring | Required |
| Nonconformance, isolated | Evaluate by severity and risk |
| Trend or statistical signal | Evaluate by significance |

## Statistical process control

Chart choice: X-bar and R for subgroups of 2-10; X-bar and S for subgroups above 10;
individuals and moving range for single measurements (batch processes, destructive
tests); p-chart for proportion defective with varying sample size; np-chart for
count defective with fixed sample size; c-chart for defects per unit with fixed
opportunity; u-chart for defects per unit with varying opportunity.

Run rules (Nelson-style) that signal special causes: one point beyond three sigma;
nine consecutive points on one side of the center line; six consecutive points
steadily rising or falling; fourteen points alternating up and down. Act on the
first immediately; investigate the others before the process drifts out of
specification.

**In control is not in specification, and in specification is not in control.**
Adjusting a stable process in response to common-cause variation (tampering)
increases variation; adjust only for confirmed special causes. A capable but
off-center process (high Cp, low Cpk) needs centering, not tighter variation.
Customer-specific capability thresholds (for example Cpk at least 1.33 for
established processes in some sectors) come from the customer or sector standard.

## Escalation triggers (adapt in the procedure)

| Trigger | Action |
|---|---|
| Safety-critical nonconformance | Immediate notification of quality and regulatory owners |
| Field failure or complaint | Dedicated investigator within hours |
| Repeat failure mode | Mandatory CAPA and management visibility |
| Suspected falsified supplier documentation | Quarantine all material from that supplier; involve regulatory and legal owners |
| Nonconformance on shipped product | Customer notification protocol and containment |
| External audit finding | Response plan and management review |
| CAPA overdue beyond the escalation threshold | Management resource decision |
