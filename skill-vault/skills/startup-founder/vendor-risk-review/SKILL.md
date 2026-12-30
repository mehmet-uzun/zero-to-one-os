---
name: vendor-risk-review
description: "Periodic review of existing vendors and SaaS suppliers (not code dependencies): weighted scorecard keep/review/replace, SLA compliance and service credits, third-party risk tier, renewal and offboarding. TR: tedarikçi değerlendirme, üçüncü taraf risk, SLA uyumu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Vendor risk review

Review the vendors and SaaS suppliers you already pay on a fixed cadence with deterministic tools: a weighted scorecard (KEEP / REVIEW / REPLACE), SLA compliance with service-credit eligibility, a five-vector third-party risk class with mitigations, and a renewal or exit decision, so two reviewers scoring the same catalog reach the same result.

## When to use

- Quarterly or semi-annual vendor scorecard for leadership; "how are our vendors doing?"
- A tier-1 vendor keeps having incidents and you need the SLA gap and claimable credits.
- Third-party risk classification of the vendor portfolio before an audit (SOC 2, ISO 27001) or a customer security review.
- A renewal or notice deadline is 60-90 days out and you need a defensible keep, renegotiate or replace call.
- A vendor added AI features, changed sub-processors, was acquired, or had a breach.
- Offboarding a vendor: data return and deletion, access revocation, key rotation.
- Manufacturing or parts suppliers: scorecard, corrective action requests, approved supplier status.

## When not to use

- Code dependencies, packages, lockfiles, CI actions or container images: supply-chain-audit.
- Choosing a new vendor or build-vs-buy: technology-evaluator.
- Negotiating or redlining the contract text: contract-review.
- Spend categorisation, duplicate subscriptions, supplier consolidation: spend-audit.
- Your own SLOs and error budgets for systems you operate: not this skill.
- Root-cause analysis of one quality nonconformance: capa-nonconformance.
- Filling in a customer's vendor questionnaire about you: rfp-response.

## Requirements

- `python3` (standard library only) for `scripts/vendor_scorer.py`, `scripts/sla_compliance_tracker.py`, `scripts/vendor_risk_classifier.py`. No network calls.
- Inputs: a vendor catalog JSON and an SLA records JSON (schema and sources in [references/catalog-schema.md](references/catalog-schema.md)). Real measurements only; never invent uptime or incident counts.

## Steps

1. **Ask the framing questions one at a time** and lock answers 1-3 before 4-6:
   1. Tier-1 threshold: by operational dependency (revenue or operations stop if the vendor fails) or by spend? Use dependency; spend-only tiering misses cheap vendors with dangerous access.
   2. For tier-1 vendors, do you hold a SOC 2 Type II report issued within 12 months (or an ISO 27001 certificate), or only a questionnaire? Insist on the report.
   3. What is the 72-hour break-glass plan if a tier-1 vendor disappears tomorrow? It must be documented and tested yearly.
   4. When was an SLA credit last claimed? If never, check whether terms are weak or breaches go unreported.
   5. Is the offboarding checklist current (data deletion, access revocation, key rotation)?
   6. Which regimes would a vendor failure touch (health, card, personal data, financial controls)? This picks `--profile`.
2. **Build or update the catalog and SLA file.** Fill tier, data access, network access, certifications with dates, renewal terms, notice days, sub-processors, SBOM, incident-notice hours, SOC 2 sub-service method and the `ai` block. Mark unknowns as unknown (`null`); they become questions to the vendor.
3. **Run the three tools.** For catalogs above about 30 vendors or long SLA histories, run this step in a general-purpose subagent with the file paths and these commands, and take back only the digest from step 7, so raw catalogs stay out of the main context.
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   python3 "$SKILL_DIR/scripts/vendor_scorer.py" --input catalog.json --profile saas --as-of YYYY-MM-DD --output scorecard.md
   python3 "$SKILL_DIR/scripts/sla_compliance_tracker.py" --input sla.json --as-of YYYY-MM-DD --output sla.md
   python3 "$SKILL_DIR/scripts/vendor_risk_classifier.py" --input catalog.json --profile saas --output risk.md
   ```
4. **Scorecard.** Five weighted dimensions (reliability, support, security, commercial, strategic fit) re-weighted by sector profile; KEEP at 75 or more, REVIEW 50-74, REPLACE below 50. Collect any inputs the scorer lists as missing (scored as worst case) before acting on a verdict. Check the renewal calendar for URGENT and MISSED notice deadlines.
5. **SLA compliance.** State, trend and credit eligibility per SLA (2 or more breaches in 12 months, or the quarter missing the target by more than 0.5 percentage points by default). For each claimable credit, assemble the evidence and the deadline; filing it with the vendor needs the user's approval. Rules and measurement trust order: [references/sla-and-credits.md](references/sla-and-credits.md).
6. **Risk class and mitigations.** Data, financial, operational, regulatory and AI vectors; worst vector wins, two High vectors make Critical; network access overrides the business tier. The class sets assessment depth and frequency. Review each SOC 2 report (period, exceptions, bridge letter, carve-out sub-service organisations, CUECs mapped to owners) and ask the fourth-party and AI questions in [references/third-party-risk.md](references/third-party-risk.md). For goods suppliers also apply [references/supplier-quality.md](references/supplier-quality.md).
7. **Digest.** Top 3 KEEP (consider deepening), top 3 REVIEW (schedule a business review with the vendor), top 3 REPLACE (start alternatives now, do not auto-renew), all claimable credits with estimate and deadline, every Critical vendor without a mitigation owner, and notice deadlines in the next 60 days.
8. **Renewals and exits.** For each vendor near its notice deadline write the renewal brief, and for replaced vendors run the offboarding checklist and break-glass review in [references/renewal-and-exit.md](references/renewal-and-exit.md). Contract changes go to contract-review.
9. **Set the next review dates**: tier-1 quarterly, tier-2 semi-annual, tier-3 at renewal; security assessment frequency by risk class.

## Verification

- All three scripts ran on the same catalog snapshot with an explicit `--as-of` date; outputs are saved next to the catalog.
- No vendor verdict rests on inputs the scorer listed as missing.
- Every claimable credit has evidence and a deadline, or a note that the contract window was checked.
- Every Critical or High vendor has named mitigations with an owner and a date, and its latest SOC 2 report (or equivalent) was read, not just received.
- Every tier-1 vendor has a break-glass plan tested in the last 12 months, or the gap is listed.
- Script self-tests pass: `python3 -m unittest discover -s "$SKILL_DIR/tests" -v`.

## Pitfalls

- **Same scrutiny for every vendor.** A charting tool and the identity provider are not the same tier.
- **Annual review only.** Tier-1 vendors move faster than that; renewal time is too late to start.
- **Trusting the questionnaire.** It is self-attestation; read the report and its exceptions, check certificate dates.
- **Spend-based tiering.** A cheap vendor with network or data access can be the attack path.
- **Status-page SLAs.** Vendor self-reporting hides partial outages; measure what you experience.
- **Unclaimed credits.** Eligibility is not payment; claims expire.
- **Ignoring fourth parties and embedded AI.** Your data may reach subcontractors or model providers you never assessed.
- **No offboarding.** Former vendors keep accounts, keys and data unless someone removes them.
- **Gut-feel scoring.** Use the tools; change weights only with a recorded reason.

## References

- [references/catalog-schema.md](references/catalog-schema.md): catalog and SLA fields, enums, example, data sources.
- [references/sla-and-credits.md](references/sla-and-credits.md): SLI/SLO/SLA, usable SLA terms, measurement trust, credit rule, filing steps.
- [references/third-party-risk.md](references/third-party-risk.md): review vs assessment cadence, assessment by class, reading SOC 2 (carve-out, inclusive, CUECs), incident patterns, fourth parties, AI in vendor services.
- [references/supplier-quality.md](references/supplier-quality.md): goods supplier scorecard, SCAR deadlines, approved supplier list, develop or switch, inspection switching, escalation ladder.
- [references/renewal-and-exit.md](references/renewal-and-exit.md): renewal timing and brief, break-glass plan, offboarding checklist.
- `scripts/`: `vendor_scorer.py`, `sla_compliance_tracker.py`, `vendor_risk_classifier.py`; `tests/` for all three.
