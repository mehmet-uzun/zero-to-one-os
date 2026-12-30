# Deal intake for deal desk review

About 20 minutes to fill. This intake is the single source of truth for the deal: a re-price or a term change creates a new intake, never an edit in place.

The JSON blocks at the bottom feed the three scripts:

- `deal_scorer.py` reads the deal JSON
- `discount_approval_router.py` reads the discount JSON
- `terms_redliner.py` reads the terms JSON

All three also take `--policy approval_policy.json` (copy [approval_policy.example.json](approval_policy.example.json)) so the output names real approvers instead of roles.

## 1. Deal identity

| Field | Value |
|---|---|
| Deal ID | |
| Customer | |
| Deal owner (AE) | |
| Sales engineer, if any | |
| Date submitted | |
| Target close date | |
| Segment / industry | |

## 2. Why this deal is at the desk

Tick every entry criterion that applies; if none applies, the deal follows standard terms and does not need the desk.

- [ ] Discount above the AE's authority in the discount matrix
- [ ] Non-standard payment terms (longer than NET-30, quarterly or monthly billing on an annual contract)
- [ ] Multi-year contract with custom pricing
- [ ] Volume discount beyond the published tiers
- [ ] Custom SLA, custom legal terms or a customer-redlined MSA
- [ ] Deal size above the desk threshold set in policy

## 3. Commercial summary

| Field | Value |
|---|---|
| ARR | |
| Total contract value | |
| Term (months) | |
| List price (TCV before discount) | |
| Discount (%) | |
| Customer tier | enterprise / mid / smb |
| Industry profile | saas / enterprise-software / services / marketplace |

## 4. Margin

| Field | Value |
|---|---|
| Product gross margin (%) | |
| Implementation or onboarding cost | |
| Custom development or SOW work in scope? | yes / no |
| If yes, services margin (%) | |

## 5. Strategic flags

Tick only committed value, in writing. An above-band discount with no flag is presumptively unjustified.

- [ ] Logo: reference-quality name that shortens future sales cycles
- [ ] Reference: customer agreed in writing to be a reference or case study
- [ ] Expansion: named, quantified expansion commitment within 12 months
- [ ] Renewal: renewal with multi-year extension

## 6. Payment shape

| Field | Value |
|---|---|
| Payment terms (days from invoice) | |
| Billing frequency | annual upfront / quarterly / monthly |
| Multi-year discount applied? | yes / no |
| Upfront payment offered in exchange for the discount? | yes / no |

## 7. Customer-flagged redlines

List each clause the customer struck or changed; each one is a risk signal for the scorer.

1. ...
2. ...

## 8. Structured terms for `terms_redliner.py`

| Term | Value |
|---|---|
| Auto-renew? | true / false |
| Auto-renew notice days | |
| Indemnity cap (multiple of fees, `null` if uncapped) | |
| Liability cap (multiple of annual fees) | |
| DPA present? | true / false |
| EU personal data involved? | true / false |
| IP assignment | vendor / customer / ambiguous / perpetual_license_back |
| MFN clause present? | true / false |
| Exclusivity clause present? | true / false |
| Exclusivity compensated? | true / false |
| Non-solicit term (years) | |

## 9. JSON skeletons

### `deal.json`

```json
{
  "deal_id": "ACME-2026-Q2-117",
  "customer_name": "Acme Corp",
  "arr": 240000,
  "term_months": 24,
  "discount_pct": 28.0,
  "payment_terms_days": 60,
  "list_price": 333333,
  "gross_margin_pct": 78.0,
  "customer_tier": "enterprise",
  "strategic_value": {"logo": true, "reference": false, "expansion": true, "renewal": false},
  "term_redlines": ["uncapped indemnity", "MFN pricing"]
}
```

```bash
python3 scripts/deal_scorer.py --input deal.json --profile saas --policy approval_policy.json
```

### `discount.json`

```json
{
  "deal_id": "ACME-2026-Q2-117",
  "discount_pct": 28.0,
  "deal_size_arr": 240000,
  "customer_tier": "enterprise",
  "policy_thresholds": null
}
```

```bash
python3 scripts/discount_approval_router.py --input discount.json --profile saas --policy approval_policy.json
```

### `deal_terms.json`

```json
{
  "deal_id": "ACME-2026-Q2-117",
  "payment_terms_days": 60,
  "auto_renew": true,
  "auto_renew_notice_days": 90,
  "indemnity_cap": null,
  "liability_cap": 1.0,
  "dpa_present": false,
  "eu_data_involved": true,
  "ip_assignment": "ambiguous",
  "mfn_clause_present": true,
  "exclusivity_clause_present": false,
  "exclusivity_compensated": false,
  "non_solicit_years": 3
}
```

```bash
python3 scripts/terms_redliner.py --input deal_terms.json --policy approval_policy.json
```

## 10. Submitter checklist

- [ ] No blanks in section 3.
- [ ] Strategic flags reflect committed, written value, not hoped-for value.
- [ ] Every customer redline is listed in section 7.
- [ ] Section 8 matches the actual marked-up contract.
- [ ] JSON files saved next to this intake.

The packet that comes back names who must sign. The deal desk never approves the deal itself.
