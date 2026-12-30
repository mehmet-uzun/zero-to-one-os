# NIST CSF 2.0 (voluntary framework)

Version to confirm: Cybersecurity Framework 2.0, February 2024. The CSF has no
certification and no audit lane of its own. It is used to describe outcomes and to
plan improvement; any assurance comes from a separate engagement.

## Structure

| Function | Categories |
|---|---|
| Govern (GV) | Organizational context (GV.OC), risk management strategy (GV.RM), roles and responsibilities (GV.RR), policy (GV.PO), oversight (GV.OV), cybersecurity supply chain risk management (GV.SC) |
| Identify (ID) | Asset management (ID.AM), risk assessment (ID.RA), improvement (ID.IM) |
| Protect (PR) | Identity management, authentication and access control (PR.AA), awareness and training (PR.AT), data security (PR.DS), platform security (PR.PS), technology infrastructure resilience (PR.IR) |
| Detect (DE) | Continuous monitoring (DE.CM), adverse event analysis (DE.AE) |
| Respond (RS) | Incident management (RS.MA), incident analysis (RS.AN), reporting and communication (RS.CO), mitigation (RS.MI) |
| Recover (RC) | Recovery plan execution (RC.RP), recovery communication (RC.CO) |

Version 1.1 identifiers such as ID.BE, ID.SC, RS.RP or RC.IM no longer exist; update
old mappings.

## How to use it in the program

1. Write a **current profile**: for each category, the outcomes achieved today and
   the evidence that shows it.
2. Write a **target profile**: outcomes the organization decides it needs, with
   priority and owner.
3. Gap plan: actions, owners, dates. Use implementation tiers only to describe the
   rigor of the risk program, not as a maturity score to certify.
4. Reuse ISO 27001 and SOC 2 evidence through `scripts/cross_framework_mapper.py`
   (`nist_csf` id); most categories map at HIGH confidence.

Evidence profile for manifests: `--standard nist-csf`.
