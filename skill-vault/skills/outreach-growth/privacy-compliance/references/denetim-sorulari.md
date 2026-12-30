# Audit question pack: personal data protection ("show me")

Used by this skill before an internal review, after a breach, before an authority inquiry or in due diligence, and by the compliance-auditor recipe for an independent mock audit. Each question asks for evidence, not assurance. Sample 3-5 items per question; record what was sampled and what was not. Write findings as Requirement (article, paragraph) / Evidence / Gap.

| # | Ask | Show me | Fails when |
|---|---|---|---|
| 1 | Show me the register of processing with its last review date | `ropa.py validate` output; register; change log | Errors in validation; not reviewed after the last change; processor records missing |
| 2 | For this activity, what is the lawful basis per purpose? | Register rows; balancing tests; consent records; special-category conditions | Several bases claimed for one purpose; legitimate interests without a test; consent without records; Art. 9 data without a condition |
| 3 | Where is the DPIA for this high-risk processing? | Screening records; DPIAs with Art. 35(7) sections; DPO advice; prior consultation decision | Screened-in activity without a DPIA; DPIA older than the last material change; high residual risk without consultation |
| 4 | Show me a rights request from the last 90 days and its timing | Tracker `report` and `show`; response package; exemption reasoning | Overdue requests; extension notified late; erasure that skipped processors or backups |
| 5 | Show me the transfer impact assessments for the largest transfers | Transfer list; mechanism per destination; TIAs; supplementary measures; KVKK notifications | Transfers without a mechanism; US recipients without certification check; routine transfers on Art. 49 derogations |
| 6 | Show me the breach register: all breaches, not only notified ones | Register entries with facts, effects, actions, notification decisions and reasons | Only notified breaches logged; no reasoning for non-notification; no corrective action link |
| 7 | Show me three processor agreements | Agreements against the Art. 28(3) list; sub-processor lists; audit evidence | Missing clauses; vendor may use data for its own purposes; audit right never used |
| 8 | Who is the DPO or representative and how do people reach them? | Designation, published contact, reporting line, activity log | Required DPO missing; conflict of interest; contact not published |
| 9 | How is consent recorded and withdrawn? | Consent event log; downstream propagation; cookie banner behaviour | Updates in place without history; non-essential scripts load before the choice |
| 10 | How long is each data category kept and how is deletion proven? | Retention schedule; deletion job logs; backup policy | "Indefinite"; deletion manual or unlogged |

## Readiness pack for an authority inquiry

Keep current and producible within days: the register; the DPIA log for the last 24 months; the breach register; the rights request log with response times; DPO designation and activity; processor list with agreements and sub-processor flow-down; transfer mechanisms and assessments per recipient; notices with version history; KVKK: VERBIS record, inventory, retention and destruction policy, standard contract notifications.

## Output template

```markdown
# Privacy audit: <scope>
Date: YYYY-MM-DD   Auditor: <role, independent of the scope: yes/no>   Regimes: <GDPR | UK GDPR | KVKK | CCPA>
Sampled: <...>   Not sampled: <...>

## Findings
| # | Requirement (cite) | Evidence seen | Gap | Class (Major/Minor/Observation) |

## Decision
AUTHORITY-READY | GAPS IDENTIFIED | NOT READY

## Top 3 actions
| Action | Owner | Due | Closes finding # |

## Outside counsel required
<adequacy of supplementary measures, AI Act and GDPR interaction, national derogations, novel enforcement questions>
```
