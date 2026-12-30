# Nonconformance report (NCR) working template

> **STATUS: DRAFT EXAMPLE. Not an approved record.** Copy into the controlled system
> and adapt to the organization's procedure. Disposition authority stays with the
> named review board or role.

| Field | Entry |
|---|---|
| NCR ID | `<per numbering scheme>` |
| Found by / date / location | `<role>` / `<YYYY-MM-DD>` / `<incoming, in-process, final, field, audit, system>` |
| Item | `<part or product, revision, lot or serial, work order or PO, system or service>` |
| Requirement violated | `<specification, drawing, procedure or control ID>` |
| Observed vs required | `<measurements or facts against the requirement>` |
| Quantity affected / suspect | `<n>` / `<n>` |
| Evidence | `<photos, data, record IDs>` |

## Containment (before root cause)

| Action | Scope (lots, stock, WIP, shipped, other sites) | Owner | Done | Evidence |
|---|---|---|---|---|
| `<quarantine / hold / stop shipment / disable access>` | `<entry>` | `<role>` | `<date>` | `<ID>` |

Extent check: other lots from the same supplier shipment, other units from the same
run, inventory and work in progress from the same period, product already shipped.

## Disposition (first applicable path governs)

1. **Safety or regulatory characteristic affected:** no use-as-is; rework to full
   conformance or scrap, unless a formal risk assessment and any required
   notification support another path.
2. **Customer requirement tighter than design:** obtain customer concession first.
3. **Functional impact:** engineering decides form, fit, function; use-as-is only with
   documented justification inside the review board's authority.
4. **Reworkable:** rework with an approved instruction, then re-inspect to the
   original requirement.
5. **Supplier-caused:** return to vendor with a supplier corrective action request;
   escalation of supplier performance follows `vendor-risk-review`.

| Decision | Rationale | Authority | Customer or regulator involvement | Approval |
|---|---|---|---|---|
| `<use-as-is / rework / repair / return / scrap>` | `<entry>` | `<role>` | `<entry or none>` | `<record ID>` |

## CAPA decision

| Question | Answer |
|---|---|
| Recurrence of a known failure mode (count in the look-back window)? | `<n>` |
| Safety, data-protection or regulatory impact? | `<yes/no>` |
| From a complaint, field failure, external finding or trend signal? | `<yes/no>` |
| CAPA opened, linked, or not required (with rationale)? | `<CAPA ID or rationale>` |

## Closure

- [ ] Containment complete across the full extent
- [ ] Disposition executed and verified (re-inspection after rework)
- [ ] CAPA decision recorded and approved
- [ ] Records filed with traceability to lot or serial
