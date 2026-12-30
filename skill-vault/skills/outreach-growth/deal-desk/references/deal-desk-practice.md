# Deal desk operating practice

How a deal desk works as the gate between sales and finance or legal, and the defaults the scripts encode.

## Why a deal desk exists

1. The same discount always routes the same way (consistency and audit trail).
2. Gross margin is defended by quantifying the margin actually lost, not the discount percentage.
3. Legal review is spent only on deals whose terms need it.
4. Simple deals stay fast: low-authority hops sign small asks; senior attention is reserved for consequential ones.

Without a desk, every above-band deal is a one-off negotiation between a rep and a finance leader: slow, inconsistent and a source of pricing drift.

## Operating tenets

1. **Never auto-approve.** Every verdict, including APPROVE, names the humans who must sign.
2. **Margin, not discount.** Under fixed delivery cost, a 30% discount on an 80% margin product destroys 37.5% of the margin dollars. See [discount-economics.md](discount-economics.md).
3. **Stop at the lowest hop with authority.** Over-routing teaches reps to over-discount because they expect senior attention anyway.
4. **Critical signals override the composite.** A high score with uncapped indemnity is still a DECLINE.
5. **Modifiers are explicit.** Enterprise floor and SMB fast lane appear in the output; hidden skips destroy the audit trail.
6. **The desk routes, it does not negotiate.** It hands the negotiation to the named human with a recommended position.
7. **One intake per deal version.** A re-price or term change creates a new intake.
8. **Name the human, not the role.** "VP Sales" is a role; an approver is a person. Names come from the policy file.

## When a deal enters the desk

- Discount above the AE's authority in the discount matrix.
- Non-standard payment terms (longer than NET-30, or non-annual billing on an annual contract).
- Multi-year contract with custom pricing.
- Volume discount beyond published tiers.
- Custom SLA, custom legal terms, or a customer-redlined MSA.
- Deal size above the desk threshold set in policy.

Standard-price, standard-term deals do not enter the desk.

## Default discount bands

Use your documented matrix (policy file `discount_bands`) when it exists; these are customary defaults per profile.

| Band (saas) | Approver | Typical cycle |
|---|---|---|
| 0-15% | AE | same day |
| 15-25% | Sales Manager | 1 business day |
| 25-35% | Director of Sales | 2 business days |
| 35-50% | VP Sales | 3 business days |
| 50%+ | CFO + CRO | 5+ business days |

- enterprise-software shifts bands up (20 / 30 / 40 / 55): larger contract values absorb deeper discounts.
- services shifts bands down (5 / 12 / 20 / 30, top hop CFO + COO): margins are thin.
- marketplace caps tightly (3 / 8 / 15 / 25): take rate is the lever, explicit discounts are rare.

## Modifiers

- **Enterprise floor:** enterprise tier at or above the profile's ARR floor adds VP-level review even for a small discount. The customer is consequential regardless of the discount.
- **SMB fast lane:** smb tier at or below the profile's ARR ceiling, with the discount inside the second band, drops the last hop. Cycle time matters more than marginal margin defense on very small deals.

## Exceptions and policy feedback

- Log every exception with the deal, the term, the requester and the approver.
- Review the exception log every quarter. A term that is requested and granted again and again should become a standard option in the matrix, not a recurring exception; a term that keeps being refused should be documented as non-negotiable.
- Policy changes (bands, thresholds, standard terms) belong to `commercial-terms-governance`, not to a single deal review.

## Price guidance format

When the desk proposes a counter-position, give a model and a range, never a single number: for example "stay inside the 15-25% band; trade anything above 20% for a multi-year prepay or a written reference commitment". The approver picks the number.

## What a review packet contains

- Composite score with the per-dimension breakdown and rationale lines.
- The approver chain with names, the hop where the discount lands marked, and estimated cycle days.
- Every critical signal (uncapped indemnity, MFN, perpetual license-back, uncompensated exclusivity, missing DPA, impaired margin).
- The counter-position for every HIGH or CRITICAL term finding.
- Lifetime margin given up over the term, in money, not percent.
- One explicit sentence: "This is a routing recommendation; the named approvers must sign."
