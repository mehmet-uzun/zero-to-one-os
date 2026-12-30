# Input schema

All three scripts read one JSON file shaped `{"customers": [ {...}, ... ]}`. One record can carry the fields for all three scripts; each script reads only its own blocks. A full example with four accounts is in [../assets/sample_customer_data.json](../assets/sample_customer_data.json).

A field that is absent, `null`, an empty string or the string `"unknown"` is reported in `missing_fields` and sets `needs_human_review: true`. The script still produces a number (with a neutral default) so the run does not stop, but that number must not be presented as a classification until the gap is filled or the user accepts it.

## Common fields

| Field | Type | Notes |
|---|---|---|
| `customer_id` | string | Stable ID from the CRM or CS tool |
| `name` | string | Account name; keep exports internal |
| `segment` | string | `enterprise`, `mid-market`, `smb` (aliases such as `Mid Market`, `mid_market`, `SMB` are accepted). Anything else falls back to mid-market benchmarks and is flagged |
| `arr` | number | Current annual recurring revenue, one currency for the whole file |
| `contract_end_date` | `YYYY-MM-DD` | Used by the churn analyzer for renewal urgency |

## Health score calculator

| Block.field | Unit | Meaning |
|---|---|---|
| `usage.login_frequency` | 0-100 | % of expected login days with a login |
| `usage.feature_adoption` | 0-100 | % of available core features actively used |
| `usage.dau_mau_ratio` | 0-1 | Daily active / monthly active users |
| `engagement.support_ticket_volume` | count | Tickets in the period (fewer is better) |
| `engagement.meeting_attendance` | 0-100 | % of scheduled customer meetings attended |
| `engagement.nps_score` | 0-10 | Account-level NPS response (average of respondents) |
| `engagement.csat_score` | 1-5 | Average CSAT |
| `support.open_tickets` | count | Currently unresolved tickets |
| `support.escalation_rate` | 0-1 | Share of tickets escalated |
| `support.avg_resolution_hours` | hours | Mean time to resolution |
| `relationship.executive_sponsor_engagement` | 0-100 | CSM-rated sponsor engagement |
| `relationship.multi_threading_depth` | count | Engaged stakeholder contacts |
| `relationship.renewal_sentiment` | enum | `positive`, `neutral`, `negative` (`unknown` is flagged) |
| `previous_period.{usage,engagement,support,relationship,overall}_score` | 0-100 | Optional; last period's scores for trend. Without them the trend is `no_data` |

## Churn risk analyzer

| Block.field | Unit | Meaning |
|---|---|---|
| `usage_decline.login_trend` | % change | Negative = decline (for example `-25`) |
| `usage_decline.feature_adoption_change` | % change | Negative = decline |
| `usage_decline.dau_mau_change` | ratio change | Absolute change, for example `-0.12` |
| `engagement_drop.meeting_cancellations` | count | Cancelled or declined meetings in the period |
| `engagement_drop.response_time_days` | days | Typical customer reply time |
| `engagement_drop.nps_change` | points | Change since last survey |
| `support_issues.open_escalations` | count | Open escalations |
| `support_issues.unresolved_critical` | count | Unresolved P0/P1 tickets |
| `support_issues.satisfaction_trend` | enum | `improving`, `stable`, `declining`, `critical` |
| `relationship_signals.champion_left` | bool | Internal champion departed |
| `relationship_signals.sponsor_change` | bool | Executive sponsor changed |
| `relationship_signals.competitor_mentions` | count | Competitor mentions in calls or tickets |
| `commercial_factors.contract_type` | enum | `annual`, `quarterly`, `month-to-month`, `multi-year` |
| `commercial_factors.pricing_complaints` | bool | Pricing objections raised |
| `commercial_factors.budget_cuts_mentioned` | bool | Budget cuts or cost reduction mentioned |

## Expansion opportunity scorer

| Block.field | Type | Meaning |
|---|---|---|
| `contract.licensed_seats` | count | Seats paid for |
| `contract.active_seats` | count | Seats active in the period |
| `contract.plan_tier` | string | Must match a key of `tier_uplift` in the config (default: `starter`, `professional`, `enterprise`, `enterprise_plus`); otherwise flagged |
| `contract.available_tiers` | list | Tiers sold to this account; order does not matter, the next tier up is chosen |
| `product_usage.<module>` | object | `{"adopted": bool, "usage_pct": 0-100}`; module keys should match `module_revenue_fraction` or the default fraction is used |
| `departments.current` | list | Departments using the product (may be empty) |
| `departments.potential` | list | Departments that could adopt it (may be empty) |

## Mapping an export

1. Export one row per account from the CRM, CS platform, product analytics and helpdesk. Note the export date: that date is the `--as-of` value for the churn run.
2. Join on the account ID and convert to the units above (percentages as 0-100, ratios as 0-1).
3. Leave a field out rather than guessing it. The scripts flag it and the gap goes on the open-questions list.
4. Validate before scoring: `python3 -m json.tool customers.json > /dev/null`.

## Config file

[../assets/cs_config.example.json](../assets/cs_config.example.json) lists every tunable default (dimension and signal weights, segment thresholds and benchmarks, renewal multipliers, tier uplift, module price fractions, seat trigger, priority revenue cap). Copy it, change only what the user confirmed, and pass `--config`. Weights in a section must sum to 1.0 or the script exits with an error. Keys starting with `_` (such as `_comment`) are notes and are ignored. Reports show `methodology: custom` when the script's section sets at least one non-note key.
