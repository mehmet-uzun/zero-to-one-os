# Channel data template

About 20 minutes to fill. The three scripts read JSON; this template gives each schema with notes on what to put and why. If a value is unknown, leave it `null` (or `0` with a note) and say so: the scripts surface unknowns instead of silently substituting.

---

## Intake checklist (before filling anything)

- [ ] "Channel" means a coherent go-to-market motion (`direct`, `partner-led`, `marketplace`, `reseller`, `oem`), not a marketing source.
- [ ] Overhead is allocated with the **same** method and basis (revenue share or activity driver) for every channel.
- [ ] Retention is measured **per channel**, not pooled.
- [ ] "Channel-sourced" meets the strict definition: the partner originated the opportunity and brought it unqualified. Influenced deals are listed separately.
- [ ] An attribution model exists for MDF and partner pipeline (written before the program, not reconstructed).
- [ ] Industry profile chosen: `saas | api | enterprise-software | marketplace | hardware`.

---

## Template 1: `cost_to_serve_calculator.py`

One channel, or all of them under `"channels"` (preferred: enables the cross-channel consistency check).

```json
{
  "channels": [
    {
      "channel_name": "partner-led-emea",
      "deal_volume": 80,
      "gross_revenue": 4000000,
      "gross_margin_pct": 78,
      "costs": {
        "sdr_attribution": 60000,
        "ae_attribution": 240000,
        "sales_engineer_attribution": 90000,
        "channel_manager_attribution": 180000,
        "customer_success_attribution": 120000,
        "support_attribution": 70000,
        "marketing_attribution": 50000,
        "partner_discount": 600000,
        "partner_MDF": 80000,
        "partner_enablement_time": 40000,
        "certification_investment": 20000,
        "channel_conflict_overhead": 15000,
        "tooling_attribution": 25000,
        "overhead_allocation_pct": 15.0,
        "overhead_allocation_basis": "revenue"
      }
    }
  ]
}
```

| Field | What to put |
|---|---|
| `channel_name` | The GTM motion. Names containing `partner`, `reseller`, `oem`, `marketplace`, `distributor` or `alliance` (or any channel with partner discount or MDF) get partner hidden-cost checks. |
| `deal_volume` | Closed-won deals, trailing twelve months (TTM). |
| `gross_revenue` | ARR (or annualized contracted revenue) closed in the same TTM window, at the customer price. |
| `gross_margin_pct` | Optional. Product gross margin (revenue minus COGS). Enables the loaded contribution margin line. |
| `sdr_attribution`, `ae_attribution` | Loaded cost of SDR / AE time on this channel (30% of SDR time = 30% of SDR loaded cost). |
| `sales_engineer_attribution` | SE / solution architect time; often underestimated for partner-led because it includes partner technical enablement. |
| `channel_manager_attribution` | Loaded channel-team cost attributed to this channel. $0 for direct; never $0 for a partner channel. |
| `customer_success_attribution`, `support_attribution` | CS and support allocation. Track tickets by sourcing channel: partner-sourced customers often escalate faster. |
| `marketing_attribution` | Demand generation, content, events for this channel. |
| `partner_discount` | Total dollars kept by partners as discount or margin, TTM. |
| `partner_MDF` | Market development funds disbursed. |
| `partner_enablement_time` | Loaded cost of your team's time enabling partners. Rarely zero in reality. |
| `certification_investment` | Partner certification, training events, ongoing enablement spend. |
| `channel_conflict_overhead` | Time and cost resolving direct-vs-partner deal conflicts (often 5-8% of channel-team time). |
| `tooling_attribution` | CRM seats, partner relationship management tools, channel-specific tooling. |
| `overhead_allocation_pct` | Shared overhead allocated to this channel as % of channel revenue. Same method for all channels. |
| `overhead_allocation_basis` | `revenue`, `deal_count` or `activity`. Must be identical across channels. |

---

## Template 2: `channel_roi_analyzer.py`

All channels in one file.

```json
{
  "profile": "saas",
  "channels": [
    {
      "channel": "direct",
      "investment_ttm": {"programs": 200000, "headcount_cost": 1600000, "partner_program_cost": 0,
                         "mdf": 0, "tooling": 80000, "training": 60000},
      "returns_ttm": {"new_arr": 3800000, "expansion_arr": 900000, "retained_arr_attributable": 2400000},
      "history": [{"invested": 1200000, "returns": 5000000}, {"invested": 1550000, "returns": 6100000}]
    },
    {
      "channel": "partner-led",
      "investment_ttm": {"programs": 150000, "headcount_cost": 360000, "partner_program_cost": 280000,
                         "mdf": 120000, "tooling": 30000, "training": 80000},
      "returns_ttm": {"new_arr": 1400000, "expansion_arr": 200000, "retained_arr_attributable": 900000,
                      "influenced_arr": 600000, "mdf_attributable_pipeline": 420000}
    }
  ]
}
```

| Field | What to put |
|---|---|
| `profile` | `saas`, `api`, `enterprise-software`, `marketplace` or `hardware`: sets the LTV multiplier, default spend elasticity and cash ROI target. |
| `investment_ttm.programs` | Program spend (events, content, campaigns). |
| `investment_ttm.headcount_cost` | Loaded headcount dedicated to the channel. |
| `investment_ttm.partner_program_cost` | Partner program operating cost (portal, partner-only marketing). Not MDF. |
| `investment_ttm.mdf` | Market development funds. |
| `investment_ttm.tooling`, `.training` | Channel tools; internal and partner training. |
| `returns_ttm.new_arr` | New ARR the channel **sourced** (originated and qualified), TTM. |
| `returns_ttm.expansion_arr` | Expansion ARR from customers this channel sourced. |
| `returns_ttm.retained_arr_attributable` | Renewed ARR from customers this channel sourced. |
| `returns_ttm.influenced_arr` | Optional. ARR the channel only influenced; reported, excluded from returns. |
| `returns_ttm.mdf_attributable_pipeline` | Pipeline attributable to MDF within two quarters. Missing while MDF > 0 is flagged. |
| `history` | Optional, 2+ past periods of `{"invested", "returns"}`: the spend elasticity is fitted from them instead of the profile default. |
| `spend_elasticity` | Optional override of b (0-1) when you have an estimate but no history. |

---

## Template 3: `channel_mix_optimizer.py`

```json
{
  "profile": "saas",
  "channels": [
    {"name": "direct", "deal_count_ttm": 120, "arr_ttm": 6000000, "avg_deal_size": 50000,
     "gross_margin_pct": 78, "cac": 18000, "sales_cycle_days": 75, "retention_rate": 0.92,
     "expansion_rate": 1.18, "partner_discount_pct": 0, "max_share_pct": 60},
    {"name": "partner-led", "deal_count_ttm": 80, "arr_ttm": 4000000, "avg_deal_size": 50000,
     "gross_margin_pct": 78, "cac": 10000, "sales_cycle_days": 90, "retention_rate": 0.86,
     "expansion_rate": 1.08, "partner_discount_pct": 15}
  ],
  "constraints": {"min_direct_pct": 30, "max_partner_concentration_pct": 50},
  "ltv_horizon_years": 5
}
```

| Field | What to put |
|---|---|
| `name` | Channel name. `direct`, `inside` or `outbound` count toward the direct floor; `partner`, `reseller`, `channel`, `oem`, `marketplace`, `distributor`, `alliance` (or any `partner_discount_pct` > 0) toward the partner ceiling. |
| `avg_deal_size` | Annual contract value at the customer price. |
| `gross_margin_pct` | **Product** gross margin (revenue minus COGS). Not the cost-to-serve margin from Template 1, which already contains the partner discount and sales costs and would double-count them. |
| `cac` | Fully loaded CAC per new deal for this channel. Cross-check it against cost per deal from Template 1. |
| `retention_rate` | **Required.** Annual gross retention for customers from this channel (0.92 or 92). |
| `expansion_rate` | Expansion multiplier applied to LTV (1.0 = none, 1.10 = +10%). |
| `partner_discount_pct` | Share of the price kept by the partner (0 for direct). |
| `max_share_pct` | Optional capacity cap: the largest share of acquisition investment this channel can absorb. Without caps the linear objective puts everything into the best channel. |
| `constraints.min_direct_pct` | Floor on the direct share of investment. |
| `constraints.max_partner_concentration_pct` | Ceiling on any single partner-type channel. |
| `ltv_horizon_years` | Optional, default 5. LTV counts at most this many contract years; without a horizon, 92% retention implies a 12.5-year life. |

---

## Run order

```bash
python3 scripts/cost_to_serve_calculator.py --input channel-cts.json --output markdown > out-cts.md
python3 scripts/channel_roi_analyzer.py --input channel-roi.json --profile saas --output markdown > out-roi.md
python3 scripts/channel_mix_optimizer.py --input channel-mix.json --profile saas --output markdown > out-mix.md
```

Bring all three reports to the channel review.
