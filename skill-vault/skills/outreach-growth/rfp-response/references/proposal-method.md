# Proposal method and win-odds model

The capture and proposal-management practice this skill operationalizes, plus the rationale behind each factor in `scripts/winrate_predictor.py`. The ranges below are industry-reported figures that vary by market; treat them as directional calibration, not facts about your pipeline.

## Core idea: deals are won in capture, not in writing

Most of an RFP outcome is set before the RFP is issued: who shaped the requirements, who has a champion, who the incumbent is. The response phase executes a strategy; it cannot create one from nothing. That is why the skill scores relationship, entry timing and incumbency alongside requirement fit, and why a clean document cannot rescue a structurally lost pursuit.

## Building blocks

### Compliance matrix

Every requirement maps to a response section and page. Evaluators score against a matrix; a response without one forces the evaluator to search, and what they cannot find scores zero. `rfp_parser.py` assigns the requirement IDs (keeping the buyer's own reference numbers), `response_drafter.py` builds the matrix, and you fill the "Response section / page" column as the answer document takes shape.

### Win themes are buyer-side

A win theme answers "why you over the alternative, on the criteria the buyer named", stated as a buyer outcome ("your operations team cuts incident response time without adding headcount"), not as a seller boast ("we are the leader in X"). A theme that touches only one requirement is decorative; a strategic theme runs through several MANDATORY and WEIGHTED sections. Ghosting (framing the competitor's weakness through your strength without naming them) belongs inside themes, never as a direct attack.

### Proof points and substantiation

Every assertion needs evidence an evaluator can verify independently. Types the drafter recognizes:

| Type | What it is | Best possible match |
|---|---|---|
| case_study | Customer story with quantified outcome, approved for use | STRONG |
| cert | Third-party certification or audit report | STRONG |
| technical_attestation | Internal but checkable document: architecture doc, runbook, policy | STRONG |
| benchmark | Quantified comparison with stated method and date | STRONG |
| customer_quote | Attributed, customer-approved quote | PARTIAL |

STRONG needs at least 2 tag matches and a STRONG-capable type. One match, or a quote, is PARTIAL. No match, or no verifiable source, is GAP.

A useful answer pattern per requirement: the buyer's need in their words, the outcome you deliver, how (the solution), and the evidence that closes the answer. An answer without the evidence step is a claim, not an answer.

### Win probability is bounded by the weakest MANDATORY

Ninety percent fit on nine MANDATORY items and a GAP on the tenth is not a 90% bid: until that gap is closed or a partner covers it, the response can be disqualified outright. The predictor therefore caps the verdict at PARTNER-BID whenever `mandatory_gap_count > 0`.

### Bid / no-bid gate

A pre-committed gate is the single biggest lever on win rate: teams that qualify out of weak pursuits concentrate effort on winnable ones. Set the threshold before reading the RFP so the decision cannot be rationalized after the fact.

### Review cycle

Use staged reviews with fresh reviewers: a compliance check against the matrix after the outline, a draft review that scores the response as an evaluator would, a final review for consistency and sign-off, then submission by a human, and a debrief after the award decision whatever the outcome.

## Factor rationale for `winrate_predictor.py`

| Factor | Model value | Why (industry-reported ranges) |
|---|---|---|
| Base win rate | fit-driven, 0-80 | Average competitive B2B RFP win rate is often cited around 15-25%; disciplined qualification lifts it to roughly 35-45%; respond-to-everything teams fall to 5-12%. The 20% no-bid line sits below the disciplined floor. |
| Incumbent strong | -30 | Incumbents reportedly win about 70-80% of renewal RFPs unless there is a named failure event (breach, missed SLA, leadership change). |
| Incumbent weak | -10 | Incumbent present but with a known displacement trigger. |
| Late entry | -15 | Vendors who first engage after issue reportedly win around 8-12% versus 25-35% for vendors involved in capture; the RFP was likely shaped around someone else's strengths. |
| Champion | +25 | An internal advocate is reported to lift win rate by 20-30 points over "warm but no champion"; the model uses the lower bound. |
| Warm relationship | +10 | Prior engagement without an advocate. |
| Decision-criteria alignment | +10 / 0 / -10 | The effect is roughly bimodal: above about 80% alignment win rate roughly doubles; below 50% it collapses. A step function reflects that better than a curve. |
| Competitor count | +20 / +5 / 0 / -10 / -20 | Reported win rates fall from about 60-80% when you are effectively sole source, to 35-50% with 2 bidders, 20-30% with 3, 12-18% with 4-5 and 5-10% with 6 or more. |
| Deal size above average | -5 | Bigger deals draw more scrutiny and more bidders. |

### Industry profiles

| Profile | Shift | Reason |
|---|---|---|
| enterprise-software | +5 | Long, technical evaluations that reward fit-honest vendors |
| saas | 0 | Baseline |
| services | -5 | Weaker differentiation, harder to defend price |
| healthcare | -10 | Regulatory and security depth, risk-averse procurement, long pilots |
| government | -15 | Compliance-heavy, incumbent-favoring, long evaluation timelines, strict format rules |

### What the model deliberately ignores

- Price positioning: consume your pricing as an input; pricing design is `pricing-and-offers`.
- Production polish: it matters a few points at the margin and never overrides fit, themes and relationship.
- Evaluator psychology: evaluators score on the rubric they are given; work within the rubric.

## Security and vendor questionnaires

- Answer each question with Yes / No / Partial / Not applicable plus an evidence reference (report section, policy name and version, control ID).
- "Yes" without evidence is a claim; mark it PARTIAL until the evidence exists.
- Keep a reviewed answer library with an owner and a review date per answer; stale answers are a common source of contradictions between questionnaires.
- Route compensating controls and exceptions to the security owner for sign-off before they go to the buyer.
