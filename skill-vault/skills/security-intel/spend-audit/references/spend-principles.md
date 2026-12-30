# Spend and subscription principles

Working principles behind the scripts. Treat the numbers below as rules of thumb to test on your own data, not as benchmarks.

## Category architecture

- The taxonomy comes first: without stable classes there is no Pareto and no year-over-year view.
- UNSPSC (the United Nations Standard Products and Services Code) has four levels: Segment, Family, Class, Commodity. Most companies only need Class level for a first pass; the built-in map has about 30 classes named in that style, not the official codes.
- Classify the good or service, not the supplier. One supplier can span several classes.
- Keep the class list stable for a year so trends stay readable; extend it with a `--map` file instead of renaming classes mid-year.

## Pareto

- A minority of classes carries most spend, but the split is empirical. Run it on your data instead of assuming 80/20.
- Spend review time should follow spend weight: the top classes deserve most of the effort.

## Supplier rationalization is three decisions

1. Keep, consolidate or exit the supplier.
2. Renegotiate, re-tender or keep terms.
3. Automate the buying (catalog, framework agreement) or keep it manual.

Collapsing the three into one decision is a common error. The useful question is not "how many suppliers should we have" but "what does the Nth supplier in this class cost us".

## Purchasing cycle

- Cycle-time distributions are skewed: catalog buys close in days, negotiated services can take months. That is why the bottleneck flag compares medians against a multiple (default 2x) of the cross-category median, not against the mean.
- Reducing approver hops is usually the cheapest process fix: route by category risk, not by amount alone.

## Subscription (SaaS) specifics

- Per-seat pricing: check active-user counts against licensed seats before renewal; unused seats are pure waste.
- Usage-based pricing scales with workload, so consolidation math differs: compare unit prices at your volume, not list totals.
- Auto-renew is the default; the renewal date is the point of maximum leverage. Vendors tend to discount more near their own quarter and year end, but only if you have time to negotiate.
- Annual prepay buys a discount and locks you in; monthly costs more and keeps the exit open. Choose per supplier criticality.
- Shadow subscriptions enter through cards and expense claims under the approval limit; marketing and engineering teams are typical entry points.
- After a replacement, the old tool's seats, data and access often linger for months; an offboarding check belongs in every audit.

## Consolidation risk

- Paper savings shrink in practice through underestimated migration cost, lost competitive tension and single-source operational risk. The script's net year-1 saving and tier-1 refusal encode the first and third.
- Spreading renewals across the year is a one-time effort that keeps leverage every year after.

## Governance cadence

- Three tiers of governance: company-wide tools (procurement-led), department tools (budget-owner-led), individual tools (expense-policy-led), each with its own approval limit and review cadence.
- Quarterly review for tier-1 and tier-2 classes; annual for tier-3.
