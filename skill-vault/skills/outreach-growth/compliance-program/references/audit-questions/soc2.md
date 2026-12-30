# Audit question pack: SOC 2 (Type 2 focus)

For the `compliance-auditor` recipe. Each question names what to sample. Ask for
real records from operational systems, not packs assembled for the audit.

## Six questions

1. **Scope.** Which categories are in scope beyond Security, and why? Show the system
   description: services, components, boundaries, subservice organizations (carve-out
   or inclusive) and the complementary user entity controls.
   *Sample:* system description revision; customer commitments that drove the scope.
2. **Cycle coverage.** Did any control skip a cycle in the observation period?
   *Sample:* every quarter of quarterly controls (access reviews), every month of
   monthly controls (vulnerability scans), gap analysis of continuous controls
   (logging), completion inside the period for annual controls (continuity test,
   training, risk assessment).
3. **Mid-period change.** Which controls were added, changed or retired during the
   period? *Sample:* change record, effective date, rationale, impact on earlier
   samples.
4. **Exception log.** Show exceptions logged when found, not reconstructed.
   *Sample:* entries with what, when, impact, remediation, owner; assess whether any
   exception affects the overall operation of the control (frequency and pattern).
5. **Early-period evidence.** Show evidence from the first month of the period for
   each sampled criterion. Evidence concentrated in the last weeks signals a
   scramble. *Sample:* sample IDs reproducible from the source system.
6. **Reuse with ISO 27001.** Which artefacts are cited by both programs? *Sample:*
   shared artefact IDs from the evidence pool; confirm one collection serves both.

## Output skeleton

```
SOC 2 audit rehearsal: <scope>      Period: <start> to <end>
Categories in scope; subservice treatment; CUECs listed (yes/no)
Cycle coverage: controls with skipped cycles <list>
Mid-period changes: <n>, each documented (yes/no)
Exceptions: total <n>; controls with repeated exceptions <list>
Early-period evidence: complete / gaps <list>
Findings (Requirement / Evidence / Gap / Classification)
Sampled: <list>   Not sampled: <list>
Verdict: ready / gaps / not ready     Authorized decisions needed: <list>
```
