# Forecast intake template

About 20 minutes for whoever owns the CRM data. One JSON file feeds all three scripts:

- `scripts/bookings_forecaster.py --input intake.json --profile {saas|api|enterprise-software|marketplace|services}`
- `scripts/cohort_arr_projector.py --input intake.json`
- `scripts/funnel_confidence_scorer.py --input intake.json`

---

## Section 1: Target period and quota

- Start date (YYYY-MM-DD), end date (YYYY-MM-DD)
- Quota or target for the period (optional, enables pipeline / quota coverage)
- Industry profile: saas / api / enterprise-software / marketplace / services (`profile` in the JSON; `--profile` on the command line overrides it)

## Section 2: Open opportunities

One row per open opportunity, exported from the CRM:

| opp_id | stage | amount | close_date | age_days | last_activity_days |
|---|---|---:|---|---:|---:|
| OPP-101 | commit | 180000 | 2026-06-15 | 45 | 3 |
| OPP-102 | verbal | 95000 | 2026-06-22 | 60 | 7 |

Stage values (case-insensitive): `discovery`, `demo_completed`, `proposal`, `negotiation`, `verbal`, `commit`, `contract_out`, `closed_won_pending`. `age_days` = days in the current stage.

Hygiene before export:
- Drop opportunities older than 365 days that never moved stage.
- Every opportunity has a close date; close dates already in the past are fixed in the CRM first.

## Section 3: Stage win rates (last 4Q and last 12Q)

For each stage: of the opportunities that reached it in the window, the share that eventually closed-won. Fractions (0.32) or percents (32) both work. Not stage-to-next-stage conversion.

| Stage | Last 4Q | Last 12Q |
|---|---:|---:|
| discovery | | |
| demo_completed | | |
| proposal | | |
| negotiation | | |
| verbal | | |
| commit | | |

## Section 4: Median stage duration (days)

Historical median days an opportunity spends in each stage, from closed opportunities. Drives the stall rule; without it the current pipeline is used as a weaker proxy.

## Section 5: Cohorts

One entry per acquisition cohort (usually per quarter, `YYYY-Qn`):
- `cohort_id`, `acquisition_quarter`, `starting_arr`
- `gross_retention_pct_q1 ... qN`: % of the cohort's starting ARR retained at projection quarter N (cumulative; typically 85-95)
- `expansion_arr_pct_q1 ... qN`: cumulative expansion ARR as % of starting ARR at quarter N (typically 4-15)

Missing quarters use default curves (GRR 92% decaying 1 point a quarter to 85%; expansion 4% rising 2 points a quarter to 12%), and the output lists them.

## Section 6: Stage win-rate history

Per stage, the quarterly win rate for the last 12 quarters, oldest first. Name each entry after the forecaster stage it feeds. Feeds `funnel_confidence_scorer.py`; stages it rates LOW or VERY LOW go into `soft_floor_stages`.

---

## JSON skeleton

```json
{
  "profile": "saas",
  "target_period": {"start_date": "2026-06-01", "end_date": "2026-06-30"},
  "quota": 450000,
  "opportunities": [
    {"opp_id": "OPP-101", "stage": "commit", "amount": 180000, "close_date": "2026-06-15",
     "age_days": 45, "last_activity_days": 3},
    {"opp_id": "OPP-102", "stage": "verbal", "amount": 95000, "close_date": "2026-06-22",
     "age_days": 60, "last_activity_days": 7}
  ],
  "historical_conversion": {
    "stage_win_rate_last_4q": {"discovery": 0.32, "demo_completed": 0.52, "proposal": 0.60,
                               "negotiation": 0.72, "verbal": 0.84, "commit": 0.91},
    "stage_win_rate_last_12q": {"discovery": 0.38, "demo_completed": 0.58, "proposal": 0.67,
                                "negotiation": 0.76, "verbal": 0.87, "commit": 0.93}
  },
  "median_stage_age_days": {"discovery": 20, "demo_completed": 25, "proposal": 30,
                            "negotiation": 35, "verbal": 45, "commit": 30},
  "soft_floor_stages": [],
  "cohorts": [
    {"cohort_id": "2025-Q1", "acquisition_quarter": "2025-Q1", "starting_arr": 1200000,
     "gross_retention_pct_q1": 93, "gross_retention_pct_q2": 91,
     "gross_retention_pct_q3": 90, "gross_retention_pct_q4": 89,
     "expansion_arr_pct_q1": 5, "expansion_arr_pct_q2": 8,
     "expansion_arr_pct_q3": 10, "expansion_arr_pct_q4": 11}
  ],
  "projection_horizon_quarters": 4,
  "funnel_stages": [
    {"stage_name": "proposal", "conversion_pct_history": [65, 60, 70, 55, 75, 50, 80, 45, 72, 58, 68, 62]},
    {"stage_name": "verbal", "conversion_pct_history": [85, 60, 90, 40, 95, 30, 88, 55, 92, 35, 87, 50]}
  ]
}
```

## Quality gates before running

- [ ] Every opportunity has an allowed stage and a close date
- [ ] Win rates for at least 4 stages in both windows
- [ ] Historical median stage durations supplied
- [ ] At least 3 cohorts with starting ARR (4+ for leak detection)
- [ ] At least 4 quarters of win-rate history per stage (12 preferred)
- [ ] Industry profile chosen

## Run order

1. `funnel_confidence_scorer.py`: per-stage confidence bands. It prints the `soft_floor_stages` list (LOW and VERY LOW stages); paste it into the intake.
2. `bookings_forecaster.py`: three numbers and the assumption block, with soft-floor stages kept out of commit.
3. `cohort_arr_projector.py`: cohort heatmap and leaky-cohort callout.
4. One slide: three numbers, assumption block, cohort heatmap, stage confidence table.
