---
name: commercial-terms-governance
description: "Policy for who gets which commercial terms: discount matrix, approval thresholds, exception flow, partner or reseller program tiers, revenue share. TR: iskonto politikası, onay eşiği, istisna akışı, bayi programı, gelir paylaşımı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Commercial Terms Governance

Design the policy that decides who gets which commercial terms and on what evidence. Two modes share one governance logic: **discount policy** (rules for discounts off list price) and **partner program** (who becomes a partner, at which tier, with which revenue share). The output is the policy itself (matrix, exception flow, lint report, tier verdict, plan, revenue-share band), never a decision on one deal. A human approves and signs.

Paths (`scripts/...`, `references/...`, `assets/...`) are relative to the directory containing this SKILL.md. All scripts are Python 3 standard library only, accept `--input <json>` or `--sample` (and `--help`), and make no network or exec calls.

## When to use

- First formal discount policy, or the matrix is older than 6 months and discount drift shows in margin reviews.
- Reps cite "someone approved 28% last quarter" as precedent; exception counts are rising.
- The margin floor was tightened and the matrix must be rebuilt.
- A prospective reseller, OEM, integrator or "strategic alliance" asks for terms, or an existing partner underperforms.
- Designing partner tiers or a revenue-share structure.

## When not to use

- Approving one specific deal or redline (apply the published matrix; this skill produces it).
- Choosing the pricing model or list price (this governs discounts off an existing list).
- Writing proposal or contract prose.
- Acquiring a company instead of partnering (see the escalation question in `references/partner-program-rules.md`).
- Technical sales enablement and channel cost-to-serve on an already signed partner.

## Steps

1. **Pick the mode.** Discount policy or partner program. If the prompt mixes both, run the one with the clearer signal first (discount: matrix, approver, exception, margin floor; partner: reseller, OEM, revenue share, co-sell) and ask before chaining the second. Check the working directory for existing policy files, deal exports or partner agreements before asking anything. Heavy inputs (deal dump, partner contract) are processed in a forked or separate context; return at most 200 words.
2. **Ask lane-defining questions one at a time, each with a recommended answer** (lists in the references). Do not run a script until the questions in the lock group are answered.

### Discount policy mode

3. **Lock group (questions 1-4 of `references/discount-policy-rules.md`)**: observed discount distribution over 4 quarters, win rate and 12-month NRR at the current top band, who owns the margin floor vs the band cap (different people), how "strategic" is defined (testable). Then questions 5-8: compensating commitments, 3+ similar exceptions, last matrix refresh, audit trail.
4. **Intake**: fill `assets/policy_intake_template.md`. Pull the last 4 quarters of closed-won and closed-lost deals (arr, discount_pct, term_months, payment_terms_days, strategic_value, win_lost, nrr_12mo); aim for at least 50 deals. Never invent deals.
5. **Build**: `python3 scripts/discount_matrix_builder.py --input intake.json --profile saas --output json > matrix.json`. Profiles: `saas`, `enterprise-software`, `api`, `marketplace`, `services`. Each cell carries band, approver tier, margin floor, observed win rate and NRR; cells with fewer than 5 deals are marked THIN. The band comes from constraints and profile; observed data annotates it. If observed NRR is below target, review the band instead of discounting deeper.
6. **Lint**: `python3 scripts/policy_linter.py --input matrix.json`. Ten rules: L01 approver inversion, L02 inverted band, L03 margin floor under 50% (all BLOCKER); L04 coverage gap, L05 cliff edge over 10 points between adjacent cells, L06 strategic value undefined, L07 inconsistent margin floor, L08 thin data in an enterprise or strategic cell (MAJOR); L09 unreviewed cell, L10 missing exception marker (MINOR). Resolve every BLOCKER before publishing. Add `"strategic_value_definitions_supplied": true` to the matrix only when concrete tests are written down.
7. **Exception flow**: `python3 scripts/exception_router.py --input request.json` (shape: run with `--sample`). Out-of-matrix asks escalate to at least Director, get severity-scaled compensating commitments (multi-year term and prepay; plus a named expansion path; plus reference commitment and contract tightening; plus executive sponsor and a kill-switch on the expansion target), and produce a JSON audit-trail block. Three or more similar exceptions in the trailing quarter flag PRECEDENT_RISK: the matrix is wrong, rebuild it instead of approving another.
8. **Publish and review**: version the matrix; rerun builder and linter every quarter on the rolling 4-quarter corpus; track cells where observed NRR is below target.

### Partner program mode

9. **Lock group (questions 1-3 of `references/partner-program-rules.md`)**: five named end customers in the last 12 months, terms-first vs accounts-first, one-sentence joint value proposition. Then questions 4-7: break-even, kill criteria, channel conflict rules, partner vs acquisition.
10. **Intake**: `assets/partner_intake_template.md`. If it cannot be filled in honestly, stop and go back to the partner; do not guess values.
11. **Classify**: `python3 scripts/partner_tier_classifier.py --input partner.json --profile saas`. Tiers REFERRAL, RESELLER, OEM, SI_CONSULTING, STRATEGIC with hard floors; the highest tier whose floors pass and raw score is at least 60 wins. STRATEGIC needs named sourced accounts (5 in the saas profile), a multi-year commitment signal (24+ months), dedicated resources and a marketing spend floor. Output includes why not a higher tier and tier kill criteria to copy into the contract. Profiles: `saas`, `api`, `enterprise-software`, `marketplace`, `hardware`.
12. **Plan 90 days**: `python3 scripts/joint_gtm_planner.py --input gtm.json`. Validates tier vs motion (no channel-led for REFERRAL; white-label only for OEM), then emits pre-launch milestones, launch, day-45 checkpoint and 90-day success criteria with pipeline and closed-won floors.
13. **Model revenue share**: `python3 scripts/revshare_modeler.py --input revshare.json`. Band by tier and contribution depth (sourced pays the top half, influenced the bottom half; delivered-only work is paid as services, not product revenue share), per-deal margin direct vs via partner, break-even deals per year, 3-year comparison. Refuses invalid tier or contribution combinations.
14. **Decide**: take tier, plan and band to the committee. Write kill criteria, attribution rules, rules of engagement for channel conflict and an offboarding plan into the contract before signing.

## Verification

- Every number in the deliverable comes from a script run on user data; the built-in samples are shape demonstrations only (the sample matrix intentionally lints FAIL with 4 BLOCKER, 6 MAJOR, 2 MINOR).
- Discount mode: linter verdict is PASS or PASS_WITH_WARNINGS, every strategic tier has a written test, margin floor owner and band cap owner are different people, and each exception has a structured audit record outside chat or email.
- Partner mode: tier verdict shows the failed floors for higher tiers, kill criteria are quoted for the contract, break-even deals per year is compared with the projected deals.
- Run `python3 scripts/policy_linter.py --sample` and `python3 scripts/partner_tier_classifier.py --sample` as smoke tests.

## Pitfalls

- Letting precedent set policy; bands set without win-rate and retention evidence; exceptions without compensating commitments.
- Round-number cliffs (a hard threshold at a deal size) breed deal splitting and padding within a couple of quarters.
- "Strategic" without concrete tests becomes a catch-all within a quarter.
- Mixing margin-floor and band-cap ownership; both tied to one person drifts toward what they are paid on.
- Discount arithmetic: a percentage discount cuts gross profit more than proportionally. At 80% gross margin, 30% off removes 37.5% of gross profit dollars.
- Payment terms are a hidden discount: roughly days / 365 x annual cost of capital of the deal value. Compute it for your cost of capital instead of assuming a rule of thumb.
- "Partner equals anyone who asked": no independent demand means REFERRAL tier at most.
- OEM without margin to fund support; influenced-only deals paid at sourced rates; unconditional exclusivity; marketing funds without named pipeline and a quarterly true-up; no kill criteria or offboarding plan.
- Margin-floor and approver tables are inputs. Never state that a deal is approved; route to the named approver.

## References

- `references/discount-policy-rules.md`: eight anti-patterns, lint mapping, forcing questions, review signals.
- `references/partner-program-rules.md`: tiers and floors, revenue-share bands, 90-day plan, kill criteria, anti-patterns, forcing questions.
- `assets/policy_intake_template.md`, `assets/partner_intake_template.md`: intake forms with JSON skeletons.
