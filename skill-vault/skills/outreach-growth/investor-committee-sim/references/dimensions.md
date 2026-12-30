# The 28 dimensions

Seven categories, four dimensions each. Every dimension gets exactly one status. The ids are fixed: `scripts/conviction.py` refuses an input that misses one, repeats one or invents one.

## Statuses

| Status | Use it when | Effect |
|---|---|---|
| `strong_conviction` | The evidence would be quoted as a reason to invest | counts 1.0 |
| `moderate_conviction` | Adequate, neither a highlight nor a worry | counts 0.5 |
| `concern` | The evidence you have is weak or points the wrong way | counts 0.0 |
| `dealbreaker` | A flaw no strength elsewhere can offset (table below) | startup side: `hard_pass`; fund fit: caps at `more_diligence` |
| `not_applicable` | The dimension cannot apply to this model or stage (a retention metric before launch) | leaves the denominator |
| `to_confirm` | The materials are silent and the founder could supply the figure | leaves the denominator, becomes a founder question |

`strong_conviction`, `moderate_conviction`, `concern` and `dealbreaker` need an `evidence` sentence. A `to_confirm` should carry the `question` you would send the founder. Scoring rules and caps: [scoring.md](scoring.md).

## Team

| Id | What the committee asks |
|---|---|
| `team_founder_market_fit` | Have the founders lived this problem, and do they see something others in the market miss? |
| `team_complementary_skills` | Are build, sell and domain covered, and is the missing seat named with a hiring plan? |
| `team_execution_speed` | How much has shipped per month and per unit of money, and how fast do they change course? |
| `team_coachability` | When customers or advisors push back, does the plan change, or does the founder argue? |

Stage: at pre-seed the first and last matter most and gaps are normal. At seed a solo founder needs a credible plan for the missing skill. At series A speed must be shown in the record, not claimed.

## Market

| Id | What the committee asks |
|---|---|
| `market_size_credibility` | Is the size built bottom-up from countable buyers and prices, for the segment actually served? |
| `market_timing` | What changed recently (rule, cost curve, behaviour) that makes this possible or urgent now? |
| `market_growth_trajectory` | Is the segment growing, flat or shrinking, and from which source? |
| `market_entry_barriers` | What stops the next entrant: switching cost, network effect, licence, hard engineering? |

Stage: a sharp reason for "why now" can carry a loose size at pre-seed. From seed the size should be bottom-up. At series A growth needs data behind it.

## Product

| Id | What the committee asks |
|---|---|
| `product_differentiation` | What do buyers get here that they cannot get elsewhere? Matching features is not an answer. |
| `product_traction_evidence` | Paying customers, usage, signed letters of intent, pilots, qualified waitlist, scaled to the stage. |
| `product_technical_moat` | What would take a funded rival more than a few quarters to copy: data, architecture, know-how? |
| `product_user_love` | Retention, referrals nobody asked for, usage depth, what churned customers say. |

Stage: pre-seed can run on differentiation plus early signal. Seed needs paying customers. Series A needs all four, with the moat already built.

## Business model

| Id | What the committee asks |
|---|---|
| `biz_unit_economics` | Contribution per unit or customer, acquisition cost, payback. Positive, or clearly heading there? |
| `biz_pricing_power` | Has a price rise or a value-based price held without losing buyers? |
| `biz_scalability` | Does serving the next customer cost close to nothing extra, or does it need people? |
| `biz_gross_margins` | Software above about 70%, services above about 40%, hardware above about 30%. AI-heavy products may run lower if the path up is stated. |

Stage: a stated hypothesis is enough at pre-seed. At seed prices should be tested with real buyers. At series A unit economics must be proven and improving.

## Financials

| Id | What the committee asks |
|---|---|
| `fin_capital_efficiency` | Value created per unit of money spent; revenue per money raised; burn against output. |
| `fin_runway_plan` | Does the money last until the milestones the next round needs (18 to 24 months at seed)? |
| `fin_path_to_next_round` | Which milestones, by when, and are they reachable with this round? |
| `fin_revenue_quality` | Recurring, predictable and spread out, or one-off and lumpy? |

Stage: revenue quality is usually `not_applicable` at pre-seed. At series A every financial dimension needs numbers.

## Risk

| Id | What the committee asks |
|---|---|
| `risk_single_point_failure` | One customer, supplier, platform, rule or person whose loss stops the business? |
| `risk_regulatory` | Exposure to rule changes, and how prepared the team is. |
| `risk_competitive_response` | What happens when an incumbent or a funded rival copies the idea? |
| `risk_customer_concentration` | Top customer share of revenue: under about 20% at seed, under about 10% at series A. |

## Fund fit

These four describe the illustrative fund the user set up (thesis sectors, stages, check size). They never describe a real fund.

| Id | What the committee asks |
|---|---|
| `fit_thesis_alignment` | Is the sector inside the stated thesis? |
| `fit_portfolio_conflict` | Does an active holding compete directly, sit next door or sell to the same buyers? |
| `fit_stage_match` | Do stage, round size and the check range fit? |
| `fit_value_add` | Beyond money: relevant introductions, know-how, customers in the portfolio. |

## Dealbreaker table

When in doubt, mark `concern`. A dealbreaker is reserved for flaws that make the investment unworkable on their own.

| Dimension | Dealbreaker only if |
|---|---|
| `team_founder_market_fit` | No relevant experience at all and no believable answer to "why this team" |
| `team_coachability` | Hostility to feedback that is documented across several interactions |
| `market_size_credibility` | The reachable market is provably too small for a fund-returning outcome and has no expansion path |
| `product_traction_evidence` | Seed or later: no paying customer and no pipeline after 6 or more months of selling (rarely at pre-seed) |
| `biz_unit_economics` | Series A: negative, not improving, and no structural route to positive |
| `fin_runway_plan` | Under 6 months of runway, no funding in progress, milestones out of reach |
| `risk_single_point_failure` | One customer above 80% of revenue, one platform with no way out, or one rule that is under active threat |
| `risk_regulatory` | The core activity is illegal or about to be prohibited in the key markets, with no pivot |
| `fit_portfolio_conflict` | An active holding is a direct competitor in the same segment (the script sets this itself on a direct overlap) |

A dealbreaker in Team, Market, Product, Business Model, Financials or Risk forces `hard_pass`. A Fund Fit dealbreaker comes from an illustrative fund, so it caps the verdict at `more_diligence` with `FUND_FIT_DEALBREAKER_CAPPED` instead of declining the company.
