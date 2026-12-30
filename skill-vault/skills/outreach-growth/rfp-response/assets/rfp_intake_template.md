# RFP intake

Fill this in before running `scripts/response_drafter.py` and `scripts/winrate_predictor.py`. The two JSON skeletons at the bottom are the script inputs; save them as `draft_input.json` and `deal_context.json`.

## 1. Deal context

| Field | Value | Notes |
|---|---|---|
| Buyer organization | | |
| RFP title / ID | | |
| Submission deadline | | YYYY-MM-DD, with time zone |
| Questions / clarification deadline | | Often a week before submission |
| Estimated deal size (ACV / TCV) | | |
| Deal size vs our average | below / at / above | Above-average deals attract more bidders |
| Incumbent | name or "none" | |
| Incumbent strength | none / weak / strong | Strong = 3+ years and no displacement event |
| Relationship strength | cold / warm / champion | Champion = an internal advocate who will push for you |
| Champion role | | Required if warm or champion |
| Late entry? | yes / no | Yes if you first engaged after the RFP was issued |
| Decision-criteria alignment | 0-100% | How well your strengths match what the buyer says it scores |
| Competitor count | integer | Best estimate; ask the buyer if allowed |
| Industry profile | saas / enterprise-software / services / government / healthcare | Tunes `winrate_predictor.py` |
| Decision owner for bid / no-bid | role and name | The human who decides; the skill only recommends |

## 2. Proof library

One row per proof point you can actually produce. A verifiable source is mandatory: if you cannot say where an evaluator could check it, it is not a proof point.

| Name | Type | Tags (specific words from requirement language) | Verifiable source |
|---|---|---|---|
| SOC 2 Type II report (2026) | cert | soc, type, ii, certification | trust portal link or report file |
| 24/7 SOC staffing attestation | technical_attestation | soc, 24/7, coverage, on-call, rotation | runbook name, version, section |
| ... | ... | ... | ... |

Proof types:
- `case_study`: customer story with a quantified outcome, approved for external use
- `cert`: third-party certification or audit report
- `customer_quote`: attributed quote the customer approved (counts as PARTIAL at most)
- `technical_attestation`: internal but checkable document (architecture doc, runbook, policy)
- `benchmark`: quantified comparison with a stated method and date

Tag tips: use the buyer's words ("scim", "residency", "mttd"), not your marketing words. Generic words such as customer, service or solution are ignored by the matcher.

## 3. Win themes (3-5)

A win theme answers "why you over the alternative, on the criteria the buyer named", in buyer outcome language. Each must thread through at least 2 requirements or it is decorative.

1. Theme: ______ Requirements it threads through: ______
2. Theme: ______
3. Theme: ______

## 4. Bid / no-bid threshold (set before reading this RFP)

- [ ] Win estimate at least ___ %
- [ ] STRONG match on MANDATORY requirements at least ___ %
- [ ] Named champion at the buyer
- [ ] MANDATORY gap count at most ___ (0 for a solo bid)
- [ ] Industry profile allowed (for example: do you no-bid government RFPs by default?)

## JSON skeleton: `draft_input.json` for `response_drafter.py --input`

```json
{
  "rfp_requirements_path": "parsed.json",
  "proof_points_library": [
    {
      "name": "SOC 2 Type II report (2026)",
      "type": "cert",
      "requirement_match_tags": ["soc", "type", "ii", "certification"],
      "verifiable_source": "https://trust.example.com/soc2-2026.pdf"
    },
    {
      "name": "Multi-cloud logging case study (Acme Retail)",
      "type": "case_study",
      "requirement_match_tags": ["aws", "gcp", "azure", "logging", "integrate"],
      "verifiable_source": "acme-retail-case-study-2025.pdf"
    }
  ],
  "win_themes": [
    "certified 24/7 SOC coverage",
    "financial-services regulatory depth",
    "MTTD leadership vs peers"
  ]
}
```

`rfp_requirements_path` is resolved relative to this JSON file.

## JSON skeleton: `deal_context.json` for `winrate_predictor.py --input`

Copy the `fit_pct` block and `mandatory_gap_count` from `response_drafter.py --output json`.

```json
{
  "requirement_fit_pct_strong": 60.0,
  "requirement_fit_pct_partial": 25.0,
  "requirement_fit_pct_gap": 15.0,
  "mandatory_gap_count": 0,
  "incumbent_advantage": "weak",
  "relationship_strength": "warm",
  "decision_criteria_alignment_pct": 75.0,
  "late_entry": false,
  "competitor_count": 3,
  "deal_size_vs_avg": "at"
}
```

## Pipeline

```bash
python3 scripts/rfp_parser.py --input rfp.md --output json > parsed.json
python3 scripts/response_drafter.py --input draft_input.json --output markdown > matrix.md
python3 scripts/response_drafter.py --input draft_input.json --output json > matrix.json
python3 scripts/winrate_predictor.py --input deal_context.json --profile enterprise-software
```

Hard rule: never write claims for GAP rows. Surface them; a human decides to close the gap, partner-bid or no-bid.
