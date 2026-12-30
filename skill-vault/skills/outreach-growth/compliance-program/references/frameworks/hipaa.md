# HIPAA (45 CFR Parts 160 and 164)

HIPAA applies to covered entities (health plans, health care clearinghouses, and
health care providers that conduct standard electronic transactions) and to their
business associates. Whether the organization holds either role is a legal
decision; record it in the scope intake (`organization-scope-intake-template.json`,
`--standard hipaa`). There is no HIPAA certification. Breach notification deadlines
live in the `incident-reporting-obligations` skill; privacy-rule operations (uses and
disclosures, individual rights) are handled with the `privacy-compliance` skill.

## Security Rule safeguards (Subpart C)

| Safeguard | Section | Evidence |
|---|---|---|
| Security management process: risk analysis, risk management, sanction policy, information system activity review | §164.308(a)(1) | Enterprise-wide risk analysis covering all ePHI, risk management plan, activity review records |
| Assigned security responsibility | §164.308(a)(2) | Named security official |
| Workforce security, information access management | §164.308(a)(3)-(4) | Authorization, clearance, termination and access-establishment records |
| Security awareness and training | §164.308(a)(5) | Training records, reminders, malware protection, log-in monitoring, password management |
| Security incident procedures | §164.308(a)(6) | Incident log, response and documentation |
| Contingency plan | §164.308(a)(7) | Backup, disaster recovery, emergency mode, testing records |
| Evaluation | §164.308(a)(8) | Periodic technical and non-technical evaluation |
| Business associate contracts | §164.308(b), §164.314(a) | Signed agreements with required terms |
| Facility access, workstation use and security, device and media controls | §164.310 | Physical access records, disposal and re-use records |
| Access control, audit controls, integrity, authentication, transmission security | §164.312 | Unique user IDs, emergency access, automatic logoff, encryption decisions, audit logs, integrity controls |
| Policies, procedures and documentation | §164.316 | Written policies, six-year retention of required documentation, periodic review |

"Addressable" specifications are not optional: implement them, implement an
equivalent alternative, or document why neither is reasonable and appropriate.

## Risk analysis expectations

1. Inventory every system that creates, receives, maintains or transmits ePHI.
2. Document data flows: collection, storage, transmission, disposal.
3. Identify threats and vulnerabilities per system.
4. Assess current controls, likelihood and impact under approved criteria.
5. Record risk levels, the risk management plan and residual risk decisions.
6. Repeat periodically and on environmental or operational change.

## Reuse

ISO 27001 and SOC 2 evidence covers many Security Rule safeguards (map with
`scripts/cross_framework_mapper.py`, id `hipaa`). HIPAA-specific artefacts remain:
the HIPAA risk analysis scoped to ePHI, business associate agreements, the notice of
privacy practices for covered entities, and six-year documentation retention.

Proposed rule changes are not requirements until a final rule is published; check
the current regulation text before relying on any section.
