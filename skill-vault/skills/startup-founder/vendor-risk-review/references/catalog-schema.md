# Catalog and SLA record schema

All three scripts read JSON lists. `vendor_scorer.py` and `vendor_risk_classifier.py` read the same vendor catalog; `sla_compliance_tracker.py` reads a separate SLA file (one record per vendor SLA; a vendor can have several).

## Vendor catalog

| Field | Type | Used by | Notes |
|---|---|---|---|
| `name` | string | all | Display name, must match SLA records |
| `category` | string | scorer, classifier | identity, data-warehouse, crm, analytics, payments, facilities, ... |
| `annual_spend` | number | scorer, classifier | Annualised total cost in one currency |
| `contract_end_date` | YYYY-MM-DD | scorer | Renewal calendar |
| `notice_days` | integer | scorer | Non-renewal or termination notice period from the contract |
| `criticality` | tier-1 / tier-2 / tier-3 | scorer, classifier | tier-1 business stops if down; tier-2 important, workaround exists; tier-3 nice to have. Decide by operational dependency, not spend |
| `uptime_pct` | number | scorer | Last 12 months, measured (prefer your own monitoring) |
| `support_response_hours_p90` | number | scorer | P90 first response, hours |
| `incident_count_last_12m` | integer | scorer | Material incidents only |
| `security_certs` | list | scorer, classifier | SOC2, SOC2-Type-II, ISO27001, ISO27701, ISO42001, HIPAA, PCI-DSS, FedRAMP, GDPR-DPA, CCPA. Only current, verified ones |
| `renewal_terms` | enum | scorer | auto-renew, manual-renew, evergreen, fixed-term |
| `data_access` | list | classifier | PHI, PII, cardholder, source-code, financial-records, employee-records, customer-emails, logs-only, no-customer-data. Ask the vendor in writing; do not guess |
| `break_glass_plan` | boolean | classifier | True only if a documented, tested 72-hour fallback exists |
| `network_access` | boolean | classifier | Vendor has access into your network, systems or premises (remote support, maintenance, badge systems) |
| `subprocessors_disclosed` | boolean | classifier | Sub-processor and key subcontractor list received |
| `sbom_provided` | boolean | classifier | SBOM or equivalent component list received |
| `incident_notice_hours` | number | classifier | Contractual incident notification deadline |
| `soc2_subservice_method` | carve-out / inclusive | classifier | From section 3 of the vendor's SOC 2 report |
| `cuecs_reviewed` | boolean | classifier | Complementary user entity controls from that report are mapped to your controls |
| `ai` | object | classifier | `{"embedded": bool, "trains_on_customer_data": true/false/null, "model_change_notice": bool}`; null means unknown |

Missing scorer inputs are scored as the worst case and listed in the output; collect them rather than accepting the low score.

## SLA records

| Field | Type | Notes |
|---|---|---|
| `vendor` | string | Must match a catalog `name` |
| `sla_metric` | string | uptime_pct, support_p90_response_hours, ticket_resolution_hours, rpo_minutes ... |
| `target` | number | Contractual target |
| `actual_last_month` | number | Most recent full month |
| `actual_last_quarter` | number | Trailing quarter |
| `breach_count_12m` | integer | Breach events in 12 months |
| `direction` | higher / lower | Optional; otherwise inferred (response, resolution, latency, hours, minutes, mttr, rto, rpo mean lower is better) |
| `credit_delta` | number | Optional; default 0.5 in the metric's unit (percentage points for uptime). Set it for hour-based metrics |
| `monthly_fee`, `credit_pct` | numbers | Optional; give a credit estimate |
| `claim_deadline` | YYYY-MM-DD | Optional; last day to file under the contract |
| `measured_by` | string | own monitoring, vendor status page, third party |

## Minimal example

```json
[
  {"name": "Acme Identity", "category": "identity", "annual_spend": 180000, "contract_end_date": "2026-12-31",
   "notice_days": 60, "criticality": "tier-1", "uptime_pct": 99.91, "support_response_hours_p90": 4.5,
   "incident_count_last_12m": 3, "security_certs": ["SOC2-Type-II", "ISO27001"], "renewal_terms": "manual-renew",
   "data_access": ["PII", "employee-records"], "break_glass_plan": true, "subprocessors_disclosed": true,
   "sbom_provided": true, "incident_notice_hours": 24, "ai": {"embedded": false}}
]
```

Run `--sample` on any script to see a full five-vendor example.

## Where the data comes from

- Spend, end dates, renewal terms, notice periods: contracts and the finance or procurement export.
- Uptime and incidents: your own monitoring first, then a third-party probe, then the vendor's status page archive (least trustworthy).
- Support response: your ticketing system.
- Certifications: the reports and certificates themselves, with issue and expiry dates, not the vendor's website.
- Data access, AI use, sub-processors: the vendor's written answers, the DPA and the sub-processor list.
