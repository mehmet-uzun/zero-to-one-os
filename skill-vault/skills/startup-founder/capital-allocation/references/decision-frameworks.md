# Decision frameworks

## Build vs buy

| Factor | Build | Buy |
|---|---|---|
| Upfront cost | higher | lower |
| Ongoing cost | lower long term | recurring fee |
| Control | full | vendor-dependent |
| Speed | slower | faster |
| Risk | execution risk | vendor dependency |

Rule of thumb: buy if the vendor does the job at least 80% as well for less than half the build cost. Compare total cost of ownership over the same horizon (`invest_calc.py tco`), including the team's time at loaded cost and the cost of exiting the vendor.

## Lease vs buy

- Buy when you will use more than about 60% of the asset's useful life, the asset keeps its value, and depreciation helps.
- Lease when the technology changes fast, preserving cash matters, or maintenance is included.
- Always compare total cost of ownership over the same period, with the residual value of the bought asset at the end.

## Hire vs automate vs outsource

- Hire: the work needs judgment and relationships and grows with the business.
- Automate: the task is repetitive, rule-based, high volume.
- Outsource: the need is variable, specialized or not core.
- Default order: automate or outsource first; hire once the need is proven and capacity cannot keep up. Hire payback = (loaded salary + onboarding) / attributable annual revenue or saving.

## Scoring rubric (1-5 per dimension, total /30)

| Dimension | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| ROI over horizon | < 10% | 10-20% | 20-35% | 35-50% | > 50% |
| Payback | > 5 years | 3-5 years | 2-3 years | 1-2 years | < 1 year |
| Strategic fit | unrelated | | | | core to the mission |
| Risk | high, uncertain | | | | low, proven |
| Reversibility | sunk cost | | | | easy to exit |
| Cash flow impact | major drain | | | | self-funding quickly |

The script scores ROI and payback (the 2-4 bands are interpolations of the original end points); the user scores the other four. Total: 6-12 do not do it, 13-20 needs more analysis, 21-30 strong investment.

## Allocating a fixed budget

1. Rank options by IRR, highest first.
2. Exception: fund anything with payback under 6 months first (quick wins).
3. Fund in order until the budget runs out.
4. Never fund a negative-NPV option unless a strategic reason is named, with a review date.
5. Always include the best alternative use of the money, such as paying down debt (a guaranteed return equal to its interest rate).

## Proactive triggers

Raise these without being asked:

- Payback longer than the useful life: it never pays back; recommend against.
- Optimistic revenue projections: the conservative downside is the primary decision input.
- Revenue that depends on one customer or contract: concentration risk.
- Debt-financed investment: full interest cost in the NPV; discount rate at least the borrowing rate.
- Options compared over different horizons: normalize (equivalent annual value).
- Sunk-cost reasoning ("we already spent X"): past spend is irrelevant; evaluate only incremental cost and return from now on.
- No alternative use considered: add one.

## Anti-patterns

| Anti-pattern | Why it fails | Instead |
|---|---|---|
| ROI alone | ignores when cash arrives; 50% over 10 years is worse than 30% over 2 | NPV and IRR next to ROI |
| Optimistic projections | new-investment revenue is routinely overestimated | decide on the conservative downside |
| Ignoring opportunity cost | approves in isolation | compare IRR with the best alternative |
| Sunk cost | throws good money after bad | incremental cost vs incremental return |
| Different horizons | a 2-year lease vs a 7-year purchase is not comparable raw | equivalent annual value |
| No sensitivity | a point estimate hides fragility | base, upside, downside and the break-even assumption |
| Negative NPV without a named reason | value destroyed without accountability | name the strategic reason, set a review date |
| Placeholder inputs | a model with invented numbers is dangerous | ask; mark every estimate |

## Output standard

- Bottom line first: recommendation before explanation.
- Every number with its formula and inputs; every assumption listed and tagged: verified, reasonable estimate, or assumed (validate before committing).
- Results as a range with the method named (NPV at stated rate, IRR, payback), plus the probability-weighted value of three scenarios.
- One concrete next step before money is committed.
- Personal finance scope: model the household's own numbers; never recommend specific securities, funds or trades.
