---
name: customer-success
description: "Score an existing customer portfolio: health score, churn risk tiers, expansion and upsell ranking, renewal readiness, QBR and success plans, NRR and GRR. Plan customer onboarding for a new account: kickoff, first 30 days, activation plan. Müşteri sağlık skoru, churn riski, genişleme fırsatı, yenileme, QBR; müşteri onboarding, kickoff, ilk 30 gün, aktivasyon planı. İptal akışı ve dunning için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Customer success

Score an existing customer portfolio deterministically (segment-aware health with trend, weighted churn risk tiers, revenue-estimated expansion ranking), then use those scores to prepare renewal readiness, QBRs and success plans, stopping for human sign-off wherever data is incomplete or money is involved.

Paths in this file are relative to the folder that contains this SKILL.md. Resolve that folder once and use absolute paths when running commands.

## When to use

- Scoring account health across a portfolio or a single account, with trend versus last period
- Ranking churn risk before a renewal cycle and choosing an intervention playbook per tier
- Finding and ranking seat, tier, module and department expansion in healthy accounts
- Preparing renewal readiness, a QBR, an executive business review, a success plan or a 90-day onboarding plan
- Customer onboarding for a newly signed account: kickoff agenda, first 30 days plan, activation plan with milestones to first value (playbook in [references/cs-playbooks.md](references/cs-playbooks.md))
- Computing NRR and GRR for the existing base

## When not to use

- Cancel flow, save offers at cancellation, failed-payment recovery or dunning: use the conversion-optimization method
- Designing retention or win-back email and SMS flows: use the lifecycle-messaging method (hand over segment, trigger and goal from this analysis)
- Answering or triaging individual support tickets: use the support-operations method
- Approving a discount, payment terms or contract structure on one deal: use the deal-desk method
- Company-level SaaS metrics from actuals (MRR, CAC, LTV, payback): use the saas-unit-economics method
- Pipeline, lead scoring or forecast accuracy: use the revenue-operations method
- In-product onboarding screens, signup flow or activation funnel UI of a self-serve app: use the conversion-optimization method

## Requirements

- `python3` 3.8+ for the three scripts (standard library only, no network, no API key).
- Data comes from the user's own CRM, CS platform, product analytics or helpdesk as a JSON export (schema in [references/input-schema.md](references/input-schema.md)). Ask which tool or spreadsheet holds each metric; do not assume a platform exists. No external service is called.

## Rules

- **No invented numbers.** Never invent usage figures, health scores, NPS or CSAT results, churn or renewal rates, revenue or progress counts. Use only data the user supplied or confirmed; otherwise say the data is missing.
- **Defaults are illustrative.** The scripts' weights, thresholds and revenue assumptions are a template. Until the user confirms them (or supplies `--config`), label every score "default methodology, illustrative" and do not present it as a fact about an account.
- **Pause for a human** before continuing when:
  - a health or churn classification would rest on incomplete or unconfirmed data (`needs_human_review: true`)
  - a renewal, pricing or discount recommendation carries contract or revenue implications
  - a save or win-back step involves money, legal terms or executive escalation
  - the scoring method or thresholds have not been confirmed and you would have to assume them
- **Drafts only.** Do not send email, book meetings, update the CRM or offer concessions. Produce drafts and decision requests; a human acts.
- **Research limits.** When researching an account's industry or public news, use public sources only (company site, press releases, public filings, job posts, news), never pretext or log in, respect site terms, and cite a source for every external claim.

## Inputs

Ask only for what is missing:
1. Scope: whole portfolio, a segment, or named accounts; and the goal (health review, renewal prep, QBR, expansion plan)
2. The export file, or which systems hold usage, engagement, support, relationship and contract data
3. Export date (becomes `--as-of`) and the previous period's scores if trend is wanted
4. Confirmed scoring method, or permission to run with defaults labelled as illustrative
5. Segment definitions and engagement model (who is enterprise, mid-market, SMB)
6. For NRR and GRR: starting ARR, expansion, contraction and churn for the period

## Steps

1. **Inventory the data.** List which required fields exist (see [references/input-schema.md](references/input-schema.md)). Write the missing ones down as open questions; do not fill them with guesses.

2. **Build the input file.** Map the export into `{"customers": [...]}` with the stated units. Check it parses: `python3 -m json.tool customers.json > /dev/null`.

3. **Confirm the methodology.** Show the default weights and thresholds from [references/health-scoring-framework.md](references/health-scoring-framework.md). If the user changes any, copy [assets/cs_config.example.json](assets/cs_config.example.json), edit only the confirmed values and pass `--config` to every script. Otherwise record "defaults, illustrative".

4. **Score health.**
   ```bash
   python3 scripts/health_score_calculator.py customers.json --format json [--config cs_config.json] > health.json
   ```
   Check that `summary.total_customers` equals the number of input records. Read `follow_up_priority` (classification x trend) rather than the score alone: a declining Green outranks a stable Yellow.

5. **Score churn risk** with a fixed reference date so the run is reproducible:
   ```bash
   python3 scripts/churn_risk_analyzer.py customers.json --as-of YYYY-MM-DD --format json [--config cs_config.json] > churn.json
   ```
   Every customer gets a tier (critical 80+, high 60-79, medium 40-59, low under 40). Renewal within 30/60/90/180 days multiplies risk by 1.5/1.35/1.2/1.1; `renewal_overdue: true` means the end date has passed and renewal status must be confirmed.

6. **Rank expansion**, gated on health:
   ```bash
   python3 scripts/expansion_opportunity_scorer.py customers.json --health health.json --format json [--config cs_config.json] > expansion.json
   ```
   Pitch only `ready` (Green) accounts; `caution` (Yellow) needs confirmed value first; `fix health first` (Red) gets no expansion pitch; `unconfirmed` means the health class rests on incomplete data and goes to the review gate. Modules listed under `underused_modules_needing_enablement` need training, not a sales motion. Revenue figures are estimates from assumptions, never prices or quotes.

7. **Stop at the review gate.** Collect every record with `needs_human_review: true` and every pause point from the Rules into one list: account, missing fields or decision, who must answer. Present it before any recommendation built on those records. You may continue for complete records.

8. **Pick interventions.** For each critical and high account, take the tier playbook from [references/cs-playbooks.md](references/cs-playbooks.md) and make it specific: the warning signals from `churn.json`, owner, date. Concessions, pricing and contract changes appear only as options for the account or deal owner. For an internal escalation use the escalation note format in the same file.

9. **Renewal readiness.** For accounts renewing within 120 days, run the renewal timeline and the readiness checklist in [references/cs-playbooks.md](references/cs-playbooks.md). Mark each item true, false or unknown with its evidence.

10. **QBR, EBR, success plan or onboarding.** Fill the matching template in `assets/` (`qbr_template.md`, `executive_business_review_template.md`, `success_plan_template.md`, `onboarding_checklist_template.md`) with script output and confirmed figures only. Fill the "Data as of / Sources / Scoring" header line. Leave unknown cells as "not available".

11. **NRR and GRR together.** With the user's confirmed period figures:
    `NRR = (Starting ARR + Expansion - Contraction - Churn) / Starting ARR`
    `GRR = (Starting ARR - Contraction - Churn) / Starting ARR`
    Report both side by side; GRR caps at 100% and shows churn that a healthy NRR can hide. Interpretation in [references/cs-metrics-benchmarks.md](references/cs-metrics-benchmarks.md); its ranges are directional and uncited, so do not quote them as industry facts.

12. **Report.** Portfolio summary (counts per health class and risk tier, ARR at risk, estimated expansion for ready accounts), top accounts with evidence, the review-gate list, interventions with owners, and handoffs (retention or win-back email to lifecycle-messaging, ticket issues to support-operations, deal terms to deal-desk). Use only counts from this session.

## Verification

- Each script exited 0 (or 2 with `--strict`, meaning incomplete records that are listed in the review gate)
- `summary.total_customers` in all three reports equals the input record count
- Every account labelled at risk cites the specific warning signals from `churn.json`
- Every record with `needs_human_review: true` appears in the review-gate list, and no classification for it is presented as final
- The report states the methodology (`defaults` or `custom`) and the `--as-of` date
- NRR and GRR, when asked, are both shown with their inputs
- No pricing, discount, concession or contract change appears as a decision; each is a pending approval with an owner
- Script self-test after any script edit: `python3 -m unittest discover -s tests` (15 tests)

## Pitfalls

- Running the churn analyzer without `--as-of`: results change from day to day and cannot be reproduced
- Treating the default weights as calibrated; calibrate against past churn (framework file, Calibration) before relying on thresholds
- Reading a single snapshot: without `previous_period` the trend is `no_data` and priority defaults accordingly
- Mixing currencies or units (percent 0-100 vs ratio 0-1) in one file; the scores silently shift
- `plan_tier` or module names that do not match the config keys: the tier upgrade is skipped and the record is flagged
- Pitching expansion to a Red account, or counting adopted-but-unused modules as cross-sell
- Reporting NRR without GRR, or including new logos in starting ARR
- Quoting the reference ranges to a customer as industry benchmarks

## References

- [references/input-schema.md](references/input-schema.md): fields, units, export mapping, config file
- [references/health-scoring-framework.md](references/health-scoring-framework.md): dimensions, weights, thresholds, trend priority, calibration
- [references/cs-playbooks.md](references/cs-playbooks.md): engagement model, leading indicators, tier playbooks, onboarding, renewal, expansion, escalation
- [references/cs-metrics-benchmarks.md](references/cs-metrics-benchmarks.md): NRR and GRR, directional ranges
- `assets/`: sample data, example config, QBR, EBR, success plan and onboarding templates
