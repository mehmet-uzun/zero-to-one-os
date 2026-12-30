# Revenue model types

Pick the unit before entering numbers. This method models one repeatable sale (a unit) with a per-unit price, per-unit variable cost, fixed monthly cost and a startup spend. Some models fit directly, some need a mapping, some belong to another method.

| Model | Fits here? | Unit | How to map the inputs | Check first |
|---|---|---|---|---|
| Walk-in retail or food service | Yes | cup, meal, item | `price` per item; `skus` for a menu mix | Capacity per hour times opening hours; card fees and waste in variable cost |
| Product sold online | Yes | order | `price` = average order value; shipping, packaging, payment fee and returns allowance per order in variable cost | Return rate; free-shipping threshold |
| Service by the hour or job | Yes | job, hour, client-month | `price` per job; contractor hours as variable cost; own staff as fixed | Utilisation: billable hours rarely exceed 60 to 75% of paid hours |
| Marketplace or transactional | Mapped | order | `price` = take revenue per order (order value times take rate), not order value; variable cost = payment and support cost per order | Both sides of supply and demand; revenue is the take, not GMV |
| Project or contract | Mapped, rough | project | One unit per project; `ramp_per_day` as fractions (projects a day) or use months as days with care | Milestone cash timing matters more than averages; prefer a cash-flow model (financial-modeling) |
| Hardware plus subscription | Split | device | Model the device sale here; model the subscription with saas-unit-economics | Hardware margin and service margin separately |
| Subscription or SaaS | No | subscriber | Use saas-unit-economics (MRR, churn, LTV, CAC) | Churn is never zero |
| Usage-based or AI | Mapped | usage block | `price` per usage block; model and infrastructure cost per block as variable cost | Usage revenue is not recurring revenue; cost per block moves with volume |

## Notes

- Mixed menus or catalogues: use `skus` with `mix` weights (share of units sold). The blended price and blended variable cost come out weighted; shared costs such as a bag or card fee go in the top-level `variable`.
- One unit per model. If the business has two different engines (a café and a roastery wholesale line), run two inputs and add the results by hand, stating so.
- Days: `days_per_month` can be 12 numbers for closed days, seasons or Ramadan and holiday hours.
