# Spend intake template

About 20 minutes for a mid-size company. The output is three JSON files: `spend.json` for `scripts/spend_categorizer.py`, `suppliers.json` for `scripts/supplier_consolidation.py` and, optionally, `pos.json` for `scripts/purchasing_cycle_analyzer.py`.

## Step 1: gather sources (5 minutes)

Pull line-item spend from one or more of:

- Accounts payable or accounting system export (bills and payments by supplier).
- Subscription or SaaS management tool export, if one is in use.
- Corporate card export with merchant and memo.
- Expense reimbursement export.

Aim for the top 100-200 line items by spend; the top fifth of suppliers usually carries most of the money. Keep the exports outside any shared repository; they name people and amounts.

## Step 2: fill `spend.json` (15 minutes)

```json
[
  {
    "supplier": "Acme Observability Ltd",
    "description": "APM and infrastructure monitoring, enterprise tier",
    "category_hint": "monitoring",
    "annual_spend": 180000,
    "frequency": "annual",
    "currency": "USD",
    "prior_year_spend": 120000
  },
  {
    "supplier": "Acme Cloud",
    "description": "compute, object storage and managed database for production",
    "category_hint": "cloud",
    "annual_spend": 720000,
    "frequency": "monthly",
    "currency": "USD",
    "prior_year_spend": 480000
  }
]
```

| Field | Required | Notes |
|---|---|---|
| `supplier` | yes | The legal entity you pay. Used for matching only when hint and description do not match. |
| `description` | yes | What was bought, in your words. This drives categorization: one supplier selling an HR module and a finance module is two lines. |
| `category_hint` | recommended | Short keyword: monitoring, expense, crm, legal, cloud, saas, ats, travel. |
| `annual_spend` | yes | Annualized total (monthly x 12). |
| `frequency` | no | `annual`, `monthly`, `quarterly`, `as-billed`; informational. |
| `currency` | no | Default USD. One currency per file; convert first, the script refuses mixed files. |
| `prior_year_spend` | no | Enables YoY growth. `0` = new this year; omit when unknown (the class is then marked partial). |

Own vocabulary: put extra keyword rules in a separate file and pass `--map my_keywords.json`:

```json
[{"keywords": ["acme observability"], "class": "Monitoring / Observability", "family": "Software", "segment": "Information Technology"}]
```

Run: `python3 scripts/spend_categorizer.py --input spend.json --profile tech-startup --output categorized.md`
Profiles: `tech-startup`, `scaleup`, `enterprise`, `services`, `manufacturing`.

## Step 3: fill `suppliers.json` for consolidation

Use the class names from the categorizer output as `category`.

```json
[
  {
    "name": "Acme Observability Ltd",
    "category": "Monitoring / Observability",
    "annual_spend": 180000,
    "currency": "USD",
    "criticality": "tier-2",
    "contract_term_months": 12,
    "integration_count_with_other_systems": 12,
    "switching_cost_estimate": 80000,
    "absorption_cost_estimate": 0,
    "renewal_date": "2026-09-15",
    "break_glass_documented": false
  }
]
```

| Field | Notes |
|---|---|
| `criticality` | `tier-1`: revenue or operations stop if the supplier is gone for 24 hours (identity, payments, primary cloud, primary CRM; usually 5-15 suppliers). `tier-2`: important, a workaround exists. `tier-3`: nice to have. Your judgment, never inferred from spend. |
| `switching_cost_estimate` | One-time cost to move off this supplier: migration work, integration rework, parallel run, training. Required for anything you may offboard. |
| `absorption_cost_estimate` | Extra annual cost at the surviving supplier to take over this supplier's work (seats, usage tier). Default 0 overstates savings. |
| `break_glass_documented` | `true` only if a written 72-hour contingency exists for this supplier disappearing: fallback supplier, who switches, data export path, contractual exit. The plan refuses tier-1 consolidation onto a survivor without it. |

Run: `python3 scripts/supplier_consolidation.py --input suppliers.json --profile tech-startup --output consolidation_plan.md`

## Optional: `pos.json` for purchasing cycle times

```json
[
  {"category": "Outside Counsel", "request_date": "2026-01-05", "approval_date": "2026-02-15",
   "po_issued_date": "2026-02-28", "goods_received_date": "2026-02-28", "payment_date": "2026-03-30",
   "approver_hops": 4}
]
```

Run: `python3 scripts/purchasing_cycle_analyzer.py --input pos.json --output cycle.md`

## Sanity checks before running

- [ ] Top 10 line items cover at least half of total spend.
- [ ] Every line has a non-empty `description`.
- [ ] Tier-1 suppliers are marked explicitly.
- [ ] Switching cost exists for every supplier you might offboard.
- [ ] Renewal dates exist for at least the top 20 contracts.
- [ ] One currency per file.
