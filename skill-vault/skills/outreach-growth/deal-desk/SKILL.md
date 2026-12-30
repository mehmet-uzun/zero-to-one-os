---
name: deal-desk
description: "Review one closing deal: off-policy discount, margin impact, payment terms, multi-year structure, contract landmines in redlines, approver chain; scores 0-100, never approves. Anlaşma incelemesi, indirim onayı, marj etkisi, ödeme vadesi, sözleşme riski."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Deal desk

Review one closing deal before signature: quantify what the discount really costs in margin, score the deal 0-100 on five dimensions, route the discount to the named humans who must sign, and flag contract landmines in the structured terms. The output is always a recommendation; nothing is approved until the named approvers sign.

## When to use

- Sales asks for a discount above the AE's authority.
- The customer returned a redlined MSA and the terms need triage before legal.
- Finance wants a defensible margin breakdown before signing off.
- Multi-year structure, payment terms (NET-45 and longer) or prepay trade-offs need scoring.
- A renewal or expansion is bundled with a discount and policy fit must be checked.
- You are setting up a consistent deal-desk queue and need repeatable routing.

## When not to use

- Designing or changing the discount matrix, approval thresholds or exception flow: `commercial-terms-governance`. This skill applies the policy to one deal.
- Pricing model, packaging or list prices: `pricing-and-offers`.
- Reading or redlining full contract text: `contract-review`. This skill reads structured terms only.
- Writing the proposal, SOW or RFP answer: `rfp-response` for buyer-dictated RFPs, `doc-coauthoring` for free-form proposals.
- Pipeline-wide health, lead routing or forecast accuracy: `revenue-operations`.

## Hard rules

1. **Never approve.** Every verdict, including APPROVE, names the humans who must sign. Say "routes to", never "approved".
2. **Name people, not roles.** Approver names come from the user's policy file. Any role left UNNAMED is listed as an open item; "VP Sales" is not an approver.
3. **Critical signals override the score.** Uncapped indemnity, MFN, perpetual license-back, uncompensated exclusivity or a missing DPA with EU data blocks APPROVE whatever the composite.
4. **Price as a model and a range, never a single number.** The approver picks the number.
5. **No hidden skips.** Modifiers (enterprise floor, SMB fast lane) are shown; never edit a chain to drop a hop.

## Inputs

- The deal intake: [assets/deal_intake_template.md](assets/deal_intake_template.md) (deal, discount and terms JSON).
- The approval policy: copy [assets/approval_policy.example.json](assets/approval_policy.example.json) to `approval_policy.json` and fill in approver names; optionally your own discount bands and profile targets. If the user has a documented discount matrix, it goes in `discount_bands`.
- Industry profile: `saas`, `enterprise-software`, `services` or `marketplace`.

Keep heavy input out of the main context. When the intake comes with a long redlined MSA, an order form and an email thread, spawn a general-purpose subagent with this file and the documents, let it run steps 1-7, and keep only its digest (step 8) and the artifact paths in the main thread.

## Steps

1. **Check entry criteria.** The deal belongs at the desk if any applies: discount above AE authority, non-standard payment terms, multi-year custom pricing, volume discount beyond published tiers, custom SLA or legal terms, or deal size above the desk threshold. Standard deals skip the desk.

2. **Ask the forcing questions** one per turn with your recommended answer when running inline; when running as a subagent, answer from the inputs and return the open ones in the digest. Lock 1-4 before 5-7.

   | # | Question | Recommended answer |
   |---|---|---|
   | 1 | What is the gross margin at this discount, and what does next quarter's pipeline look like if these terms become precedent? | Model both. Do not route for signature until the deal owner can state the precedent risk. |
   | 2 | Is the discount inside or outside the standard discount matrix? | If outside, name the policy exception explicitly and route it to the named exception approver. |
   | 3 | What is the strategic value beyond ARR: logo, reference, expansion path? | Require a named, written and quantified commitment; hoped-for value does not count. |
   | 4 | Are indemnity and liability capped, and is there a DPA if EU personal data is involved? | Required. Uncapped indemnity blocks APPROVE regardless of margin. |
   | 5 | What are the payment terms? | Prefer NET-30. NET-45 and longer is a cash cost; quantify it. |
   | 6 | Multi-year with annual prepay, or annual auto-renew? | Multi-year prepay > annual prepay > annual auto-renew. Auto-renew with notice over 30 days is a redline. |
   | 7 | Who is the named human at each hop of the chain? | A name per hop from the policy file, not a role. |

3. **Score the deal.**
   ```bash
   python3 scripts/deal_scorer.py --input deal.json --profile saas --policy approval_policy.json
   ```
   Five dimensions: margin 30% (fixed-cost model: net margin vs target and share of margin dollars destroyed), risk 20%, strategic 15%, commercial 20% (inside or outside the discount band), term shape 15%. Verdicts: 80+ with no critical signal APPROVE; 65-79 REVIEW; 50-64 or one critical ESCALATE; below 50 or two critical DECLINE.

4. **Route the discount.**
   ```bash
   python3 scripts/discount_approval_router.py --input discount.json --profile saas --policy approval_policy.json
   ```
   Bands come from the deal's `policy_thresholds`, else the policy file's `discount_bands`, else the profile defaults. The chain stops at the lowest hop with authority; modifiers are printed.

5. **Flag the terms.**
   ```bash
   python3 scripts/terms_redliner.py --input deal_terms.json --policy approval_policy.json
   ```
   Ten patterns ranked CRITICAL to MEDIUM, each with a counter-position and a named approver. Zero findings still routes to legal sign-off. Send full contract text to `contract-review`.
   Reconcile with step 3: any CRITICAL finding here (uncapped indemnity, missing DPA with EU data, perpetual license-back, uncompensated exclusivity) is a critical signal for the packet even if the scorer did not see it in `term_redlines`, so the packet cannot recommend APPROVE. Add the finding to `term_redlines` and re-score so both outputs agree.

6. **Assemble the packet:** composite and dimension breakdown; lifetime margin given up over the term in money ([references/discount-economics.md](references/discount-economics.md)); approver chain with names, landing hop and cycle days; critical signals; counter-positions for every HIGH and CRITICAL finding; a counter-offer stated as a model and range (for example "stay within 15-25%; anything above 20% only against a multi-year prepay or a written reference commitment"); and the sentence "This is a routing recommendation; the named approvers must sign."

7. **Feed policy, do not bend it.** Log the exception. If the same exception keeps being requested, recommend a quarterly review of the matrix through `commercial-terms-governance` instead of granting it deal by deal.

8. **Return a digest of at most 200 words:** what was reviewed; top 3 findings; top 3 next actions, each with a named approver; artifact paths; and one forcing question with its recommended answer.

## Verification

- All three scripts run: `python3 scripts/deal_scorer.py --sample` (expected: composite 52.7, DECLINE, three critical signals), `python3 scripts/discount_approval_router.py --sample`, `python3 scripts/terms_redliner.py --sample`.
- The scorer, router and redliner outputs refer to the same deal ID and the same intake version.
- No role in the final packet is UNNAMED, or every UNNAMED role is listed as an open item for the user.
- Every CRITICAL and HIGH term finding has a counter-position and an approver.
- The packet contains no "approved" wording and no single-number price.

## Pitfalls

- **Discount percent is not margin loss.** Report margin dollars destroyed and lifetime margin given up, not just the percent.
- **High score, critical term.** Never skip the terms scan because the composite looks good.
- **Router used as a calculator.** It routes a proposed discount; it does not compute the right one.
- **Over-escalation.** Sending every deal to the CFO slows the funnel and trains reps to discount more.
- **Precedent drift.** One deep discount quoted by other reps becomes the de facto price; name the precedent risk in the packet.
- **Hoped-for strategic value.** Logo, reference and expansion flags count only with a written commitment.
- **Stale intake.** Editing an intake in place after a re-price breaks the audit trail; create a new one.
- **Structured terms drift from the contract.** The scanner sees only what the intake says; check section 8 against the marked-up document.
- **Profile defaults are customary, not yours.** Replace them with the user's documented matrix and targets in the policy file.

## Requirements

- `python3` (standard library only). No paid service, no network access.

## References

- [references/deal-desk-practice.md](references/deal-desk-practice.md): tenets, entry criteria, default bands per profile, modifiers, exception feedback, price guidance format, packet contents.
- [references/discount-economics.md](references/discount-economics.md): fixed-cost margin math, worked table, lifetime impact, discount creep, when a discount is justified.
- [references/contract-landmines.md](references/contract-landmines.md): the 10 patterns with triggers, counter-language and approvers.
- [assets/deal_intake_template.md](assets/deal_intake_template.md), [assets/approval_policy.example.json](assets/approval_policy.example.json).
