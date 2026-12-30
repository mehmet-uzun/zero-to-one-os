# Unit economics input template

Fill in what you know and leave the rest blank; the analysis works with partial data and lists what is missing and what was assumed.

---

**Context**
- Business model: [ ] Subscription  [ ] Transactional / e-commerce  [ ] Marketplace  [ ] Freemium / PLG  [ ] Enterprise / sales-led  [ ] Usage-based / AI
- Segment: [ ] Enterprise (ACV > 25k)  [ ] Mid-market (5k-25k)  [ ] SMB / PLG (< 5k)  [ ] Consumer
- Stage: [ ] Early (< 1M ARR)  [ ] Growth (1M-10M)  [ ] Scale (10M+)
- Unit of analysis: [ ] Customer  [ ] Subscription  [ ] Transaction  [ ] Product SKU  [ ] Active user
- Period: month / quarter: ______

**Revenue (this period)**
- Current MRR:
- MRR last period:
- New MRR (from new customers):
- Expansion MRR (upsells, upgrades):
- Contraction MRR (downgrades):
- Churned MRR:

**Customers**
- Active customers at end of period:
- New customers this period:
- Churned customers this period:

**Costs**
- Sales and marketing spend, fully loaded (media, salaries with commission and benefits, tools, agencies, S&M share of overhead):
- Gross margin % (revenue minus COGS, hosting, third-party and model costs, payment fees):
- Profit margin % (EBITDA or FCF, optional, for Rule of 40):
- Net cash burn this period (optional, for burn multiple):
- YoY revenue growth % (optional, actual):

**Optional detail (raises the quality of the answer)**
- Cohorts: per acquisition month or quarter, customers acquired, S&M spend for the cohort, monthly revenue since acquisition.
- Acquisition sources: per source (paid search, organic, referral, outbound, ...), spend, new customers, average ARPA, monthly churn.
- Non-subscription inputs: AOV and purchases per year; or GMV per user and take rate; or free users, free-to-paid conversion and free-user cost.

---

Cohort and source data can be pasted as JSON for `scripts/cohort_channel_analyzer.py`:

```json
{
  "cohorts": [
    {"label": "2025-Q1", "customers_acquired": 40, "total_cac_spend": 120000,
     "gross_margin_pct": 72, "monthly_revenue": [12000, 11700, 11500, 11300, 11200, 11100]}
  ],
  "channels": [
    {"channel": "Paid search", "spend": 30000, "customers_acquired": 25,
     "avg_arpa": 300, "gross_margin_pct": 72, "avg_monthly_churn": 2.5}
  ]
}
```

Percent fields: `gross_margin_pct` 72 or 0.72; `avg_monthly_churn` 2.5 (= 2.5%) or 0.025, and 1 means 1%. LTV uses a lifetime of 1/churn capped at 60 months; capped rows are marked.
