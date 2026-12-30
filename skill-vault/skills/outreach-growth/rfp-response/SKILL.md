---
name: rfp-response
description: "Answer an RFP, RFI, RFQ, security or vendor questionnaire in the buyer's required format: parse requirements, build an evidence matrix, audit gaps, estimate win odds, decide bid or no-bid. RFP yanıtı, güvenlik anketi, tedarikçi anketi, teklif verme kararı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# RFP response

Turn a buyer-dictated RFP, RFI, RFQ or security / vendor questionnaire into a requirement-by-requirement compliance matrix backed by verifiable evidence, an explicit gap audit, a directional win estimate and a bid / partner-bid / no-bid recommendation that a named human decides.

## When to use

- An RFP, RFI or RFQ has arrived with a deadline and the buyer dictates sections, questions, scoring and format.
- A security questionnaire (standard or buyer-specific) needs per-question answers with evidence, not prose.
- A bid / no-bid review needs a defensible, written estimate.
- There is a library of certifications, case studies and attestations but no mapping from them to the buyer's requirements.
- Leadership wants the STRONG / PARTIAL / GAP split before committing pursuit effort.
- A late-entry opportunity needs an honest read of the relationship deficit.

## When not to use

- Free-form proposals, capability statements or unsolicited proposals where you set the structure: `doc-coauthoring`. Sales collateral (deck, one-pager, ROI calculator, demo script): `sales-enablement`.
- Contract or term-sheet redlines after award: `contract-review`.
- Discount approval, margin and terms on the awarded or closing deal: `deal-desk`.
- Pricing model, packaging or list price design: `pricing-and-offers`.
- You are the buyer assessing your own suppliers: `vendor-risk-review`.

## Hard rules

1. **Never invent a claim.** A requirement without a verifiable proof point stays GAP. Do not write prose that implies coverage. A human decides: close the gap before submission, partner-bid, or no-bid.
2. **The RFP is the ground truth.** Answer what was asked, in the buyer's order, words and format. Reframing belongs in a cover letter, never in the compliance matrix.
3. **Any MANDATORY gap blocks a solo BID.** Win probability is bounded by the weakest MANDATORY requirement.
4. **Recommend, never commit.** The skill does not commit pursuit budget, contact the buyer or submit anything. Every output names the human who decides.
5. **Win estimates are directional.** Report the band, list the factors, and never present the point estimate as a forecast.

## Inputs

Argument: the RFP file path, or a pasted list of requirements.

- The RFP as markdown or plain text with headings. Convert PDF or DOCX to markdown first and keep the buyer's numbering.
- Proof library: name, type, specific tags, verifiable source for each proof point.
- Deal context: incumbent and its strength, relationship, entry timing, competitor count, deal size versus average, decision-criteria alignment, industry profile.
- The bid / no-bid threshold that was set before this RFP arrived.

Templates for all of these: [assets/rfp_intake_template.md](assets/rfp_intake_template.md).

Keep heavy input out of the main context. When the RFP is long or comes with attachments or a questionnaire of hundreds of rows, spawn a general-purpose subagent with this file, the documents and the intake, let it run steps 1-6, and keep only its digest (step 9) and the artifact paths in the main thread.

## Steps

1. **Walk the forcing questions.** When running inline, ask one question per turn with your recommended answer and wait; do not bundle. When running as a subagent, answer what the inputs allow and return the rest, each with a recommended answer, in the digest. Lock 1-3 before 4-7.

   | # | Question | Recommended answer |
   |---|---|---|
   | 1 | What is the STRONG / PARTIAL / GAP split on MANDATORY requirements? | STRONG on at least 70% of MANDATORY before bidding; any MANDATORY PARTIAL or GAP is closed before submission or the bid becomes partner or no-bid. |
   | 2 | Is there an incumbent, and how strong? | A strong incumbent (3+ years, no displacement event) costs about 30 points. Do not bid without a named displacement trigger. |
   | 3 | Did you engage before or after the RFP was issued? | After issue with no prior contact means the RFP was likely shaped for someone else; apply the late-entry penalty and say so. |
   | 4 | What are the 3-5 win themes, and does each thread through 2+ requirements? | Single-requirement themes are decorative; rewrite them as buyer outcomes that span MANDATORY and WEIGHTED sections. |
   | 5 | Can you name the verifiable source for every claim? | Every claim maps to a case study, certification, approved quote, attestation or benchmark. Unsourced claims become GAP. |
   | 6 | What bid / no-bid threshold did you set before seeing this RFP? | For example: estimate of 25% or more, STRONG on 70% of MANDATORY, a named champion. If there is no threshold, set one now or no-bid. |
   | 7 | What does the evaluation team actually score? | If weights are disclosed, weight effort by points. If not, ask through the clarification channel; being unable to ask is itself a relationship-deficit signal. |

2. **Parse the RFP on day 1.**
   ```bash
   python3 scripts/rfp_parser.py --input rfp.md --output json > parsed.json
   python3 scripts/rfp_parser.py --input rfp.md --output markdown > parsed.md
   ```
   Tags: must / shall / required / may not = MANDATORY; should or a points weight = WEIGHTED; may / preferred / desired / optional = NICE-TO-HAVE. Then check the parse by hand: compare the requirement count with a skim of the document, classify any UNCLASSIFIED rows, add requirements hidden in tables or attachments, and confirm the deadline, the clarification deadline and the format limits (page count, font, portal, file type). Flag disqualifiers immediately: certifications, data residency, insurance levels, on-site presence, local entity.

3. **Build the proof library and themes.** Fill the intake template into `draft_input.json`. Tags are specific words from the buyer's language; generic words (customer, service, solution) are ignored by the matcher. Themes are buyer outcomes, not seller boasts.

4. **Build the evidence matrix and gap audit.**
   ```bash
   python3 scripts/response_drafter.py --input draft_input.json --output markdown > matrix.md
   python3 scripts/response_drafter.py --input draft_input.json --output json > matrix.json
   ```
   STRONG = 2+ tag matches from a case study, certification, attestation or benchmark; PARTIAL = 1 match or a customer quote; GAP = no match or no verifiable source. Read three sections: MANDATORY gaps (decision required), WEIGHTED rows below STRONG ranked by points (where effort pays), and win-theme coverage (DECORATIVE themes to fix or drop). Spot-check a few STRONG rows by hand: tag matching is a heuristic, not proof that the evidence answers the question.

5. **Estimate win odds.** Copy `fit_pct` and `mandatory_gap_count` from `matrix.json` into `deal_context.json` with the deal context, then:
   ```bash
   python3 scripts/winrate_predictor.py --input deal_context.json --profile enterprise-software
   ```
   Profiles: saas, enterprise-software, services, healthcare, government. Below 20% = NO-BID; 20-34% = PARTNER-BID; 35% and above = BID; any MANDATORY gap caps the result at PARTNER-BID.

6. **Prepare the bid / no-bid packet** for the named decision owner: parsed requirement summary, matrix, gap audit, estimate with band and factor breakdown, and a comparison with the pre-committed threshold. Stop here until a human decides.

7. **Draft answers only after a BID or PARTNER-BID decision.**
   - Follow the buyer's order and numbering; mirror their terms; respect page and format limits.
   - Per requirement: answer the question directly in the first sentence, state the outcome for the buyer, explain how, and close with the evidence reference from the matrix.
   - GAP rows get an honest statement: covered by a named partner, a committed roadmap date only if one exists in writing, or "not supported". Never invented capability.
   - Questionnaires: Yes / No / Partial / Not applicable plus an evidence reference per question. "Yes" without evidence is PARTIAL.
   - Spend effort in proportion to points; the top weighted items usually carry most of the score.
   - Fill the "Response section / page" column so the matrix covers every requirement ID.

8. **Review and hand off.** Run a compliance check of the draft against the matrix, a draft review that scores it as an evaluator would, and a final consistency review. Submission is done by a human through the buyer's channel. After the award decision, log a debrief (win or loss reasons, evaluator feedback) to tune themes, proofs and the threshold.

9. **Return a digest of at most 200 words:** what was analyzed; top 3 findings; top 3 next actions, each with a named human owner; artifact paths (`parsed.json`, `matrix.md`, `matrix.json`, the estimate); and one forcing question with its recommended answer.

## Verification

- The three scripts run: `python3 scripts/rfp_parser.py --sample`, `python3 scripts/response_drafter.py --sample`, `python3 scripts/winrate_predictor.py --sample`.
- The number of requirement IDs in `parsed.json` equals the number of matrix rows, and every MANDATORY row from the document appears.
- Every STRONG and PARTIAL row has a non-empty verifiable source; no GAP row has proof text in the draft answer.
- DECORATIVE themes were rewritten or dropped; each remaining theme lists 2+ requirement IDs.
- The recommendation shows the band, the factor breakdown, the MANDATORY gap count and the named decision owner.
- In the final response, the compliance matrix maps 100% of requirement IDs to a section and page, and the format limits are met.

## Pitfalls

- **Parser blind spots:** requirements inside tables, images, attachments or appendices are missed; numbered plain-text headings without `#` are not split into sections. Convert to markdown with headings and read the whole document once.
- **Cue words mislead:** "must" inside an example or a definition creates a false MANDATORY; "preferred" inside a mandatory sentence downgrades it. Review tags on every MANDATORY and NICE-TO-HAVE row.
- **Tag matching is lexical:** a STRONG match means shared words, not that the evidence answers the question. Read the proof before citing it.
- **Stale evidence:** expired certifications, retired case studies and old answer-library entries contradict each other across bids. Check dates.
- **Re-numbering:** never renumber the buyer's requirements; cite their reference numbers.
- **Bidding on optimism:** late entry plus a strong incumbent is a structural loss; content quality rarely overcomes it.
- **Equal effort everywhere:** uniform depth across weighted items wastes the hours the top items need.
- **Missing the clarification window:** questions to the buyer usually close well before submission.

## Requirements

- `python3` (standard library only). No paid service, no network access.

## References

- [references/proposal-method.md](references/proposal-method.md): compliance matrix, buyer-side themes, proof types, review cycle, factor rationale and industry profiles for the win model, questionnaire practice.
- [references/anti-patterns.md](references/anti-patterns.md): eight failure modes and the control for each.
- [assets/rfp_intake_template.md](assets/rfp_intake_template.md): deal context, proof library, themes, threshold, JSON skeletons.
