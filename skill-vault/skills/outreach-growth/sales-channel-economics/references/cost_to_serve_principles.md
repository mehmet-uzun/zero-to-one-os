# Cost-to-serve principles

How to load channel costs honestly. Core rule: **without consistent overhead allocation, every cross-channel margin comparison is contaminated.**

## 1. Allocate by activity driver, not by revenue share alone

- Traditional revenue-share allocation makes high-volume, simple channels look unprofitable (they absorb too much overhead) and low-volume, complex channels look profitable (they absorb too little).
- Partner-led channels are usually lower volume and higher complexity, so naive allocation flatters them. Activity-based costing (allocate by the activity that drives the cost: deals, tickets, hours) corrects this.

## 2. Allocation consistency

- Same methodology, same denominator, every channel being compared. Inconsistent allocation invalidates the comparison.
- Customer and channel profitability depend on revenue AND fully loaded cost-to-serve, never on gross margin alone.
- The classic error: 25% overhead on direct, 5% on partner "because the partner handles overhead". The channel manager, partner program, certification, MDF and conflict resolution all sit in your own P&L. `cost_to_serve_calculator.py` flags a partner channel whose overhead % is under half of direct, and different allocation bases across channels.

## 3. Rolling allocation

- Update channel cost allocation at the same cadence as channel investment decisions: quarterly at minimum.
- Annual fixed allocations lock in last year's mix and prevent learning. Use a rolling four-quarter cost-to-serve for forward decisions.

## 4. Where the money hides

Ranked by typical impact, the costs teams most often leave out:

1. Technical-sale time (sales engineers and solution architects co-selling with partners). Usually the largest unattributed cost.
2. Channel-manager headcount attributed to the channel it manages.
3. Partner enablement time (your AE and SE hours training and co-selling).
4. Certification and training investment.
5. Conflict-resolution overhead.

When loaded honestly, a meaningful slice of apparent gross margin (often 5-15%) disappears from partner channels, and teams that switch to activity-based allocation commonly defund one or two channels within two quarters and grow the rest faster.

## 5. Variance inside a channel

- Cost-to-serve per customer within one channel can vary 5-10x; a channel average hides it.
- Refresh channel cost-to-serve quarterly, customer-level annually, and continuously for the top decile of accounts.

## 6. Service delivery differs by source

- Customer success, support and services cost can differ by 30-50% between direct-sourced and partner-sourced customers: partner-sourced customers may arrive less qualified, expand less, and escalate to vendor support when the partner hands tier-2 back.
- Instrument support tickets per customer by sourcing channel, not only by customer size.

## 7. Two axes, reported separately

- **Direct costs**: incurred only because the channel exists (channel manager, MDF, partner discount, certification, enablement time).
- **Allocated overhead**: shared costs apportioned by a driver (revenue share, deal count, time tracking).
- Always report the two separately so leaders see the lever they control directly. `cost_to_serve_calculator.py` prints direct lines, allocated overhead and the total.

## What the calculator reports

- Cost per deal and per dollar of ARR, cost-to-serve as % of revenue.
- Margin after cost-to-serve (before COGS). With `gross_margin_pct` (product gross margin) in the input, also the loaded contribution margin = product gross margin - cost-to-serve %.
- Hidden-cost flags for $0 partner-specific lines on partner-type channels.
- Warnings: MDF larger than discount (double-count check), overhead above 50%, partner overhead below 5%, and cross-channel allocation inconsistencies.
