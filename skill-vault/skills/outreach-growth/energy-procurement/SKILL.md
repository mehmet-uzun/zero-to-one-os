---
name: energy-procurement
description: "Use for corporate electricity and gas buying: bill component breakdown, tariff choice, demand (kW) charge reduction, supplier RFP, fixed/index/block hedge, renewable PPA, energy budget. TR: enerji tedariki, elektrik faturası, tarife, talep ücreti, PPA."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Energy Procurement

Break commercial and industrial electricity and gas cost into bill components, then decide tariff, demand-charge, supply-contract, hedge and renewable-purchase questions against an explicit budget-risk tolerance. A strategy that saves 8% but exposes the company to a large budget miss in an extreme-weather year is not a good strategy.

## When to use
- Running a supplier RFP for electricity or gas across one or many sites.
- Reading a bill or tariff and finding which component is worth optimizing.
- Reducing demand (kW) charges: load shifting, peak shaving, power factor, demand response.
- Choosing fixed vs index vs block-and-index supply, or layering purchases.
- Evaluating a physical or virtual renewable PPA, certificates, on-site generation.
- Building an energy budget, hedge policy, or variance report; reacting to a price spike.

## When not to use
- Residential or tiny-load tariff questions (no interval data, no choice of supplier).
- Pure efficiency engineering (HVAC retrofit design); use this only for the cost side.
- Legal drafting of the supply contract or ISDA terms; hand to legal.
- Trading or giving investment advice on energy derivatives; present options and risks only, decisions belong to treasury.

## Inputs to collect first
Interval meter data (15-minute kWh and kW, ideally 36 months), 12+ months of bills, current tariff or contract with expiry dates, site list with account numbers, hedge policy or variance tolerance, sustainability targets, and any open regulatory or rate proceedings. If interval data is missing, say so and limit conclusions to bill-level analysis.

## Steps
1. **Profile the load.** Compute load factor = total kWh / (peak kW x hours in period). Above 0.75: flat, easy to buy, block purchases fit. Below 0.50: spiky, demand charges dominate, peak shaving has the best return, shaped or time-of-use products fit. List the top 10 peak intervals per month; usually most share one root cause (simultaneous start-up of large loads).
2. **Decompose the bill** into the components in the table below and compute each as a share of total. Optimize components separately; one blended rate hides the opportunity.
3. **Check the market structure.** Regulated (single provider, rate schedules set by a regulator): optimization is tariff selection, demand management, on-site generation. Competitive (free choice of supplier): you can also procure supply, use brokers or aggregators, or buy wholesale. Locational pricing = energy + congestion + loss components; congestion can add several currency units per MWh at constrained nodes.
4. **Pick the supply structure** with the decision framework below.
5. **Run the RFP** (competitive markets): invite 5 to 8 qualified suppliers; supply interval data, load factor, sites, account numbers, contract end dates, sustainability requirements. Score on total delivered cost (energy plus capacity, transmission, ancillaries, risk premium), supplier credit quality, flexibility (change-of-use, early termination), and services. A supplier failure mid-contract drops you onto default-service tariff rates.
6. **Evaluate demand-charge measures** with stacked value (below), then PPA or renewable options with the PPA checklist.
7. **Set budget and monitoring:** hedge ratio, tranche calendar, triggers, monthly variance report, escalation table.

## Bill components and levers
| Component | Typical share (large C&I) | Lever |
|---|---|---|
| Energy (per kWh; flat, time-of-use, or real-time indexed) | 40-55% | Supply contract structure, hedge timing, shaped products |
| Demand (billed on highest 15-minute kW in the period) | 20-40% in variable manufacturing loads | Load shifting, staggered start-up, batteries, power factor |
| Capacity (share of system capacity cost, set by your load in a few system-peak hours of the prior year) | varies | Peak response in those hours; often the highest-return demand-response action |
| Transmission and distribution (largely non-bypassable, includes customer, demand-based and volumetric delivery) | varies | Tariff selection, peak contribution management |
| Riders and surcharges (renewable mandates, decommissioning, transition, regulatory programs) | small but moving | Track open rate proceedings; a rate case can add 0.5-1.5 currency cents per kWh |

One bad 15-minute interval can add thousands to a monthly bill. Always check the tariff for a **demand ratchet** (billed demand cannot fall below 60-80% of the highest peak in the prior 11 months): a single accidental peak 50% above normal under an 80% ratchet locks in an elevated bill for a year. Check ratchets before any facility change that could spike peak load (new line, chiller replacement start-up).

## Supply structure decision framework
| Structure | What you hold | Premium or cost | Fits |
|---|---|---|---|
| Fixed price, full requirements | Supplier takes price, volume and basis risk | Typically 5-12% above the forward curve at signing | Budget certainty beats cost minimization |
| Index (day-ahead or real-time plus adder) | You take all price risk | Lowest long-run average; full spike exposure | Tolerant culture, active risk management, caps or hedges in place |
| Block-and-index | Fixed blocks cover 60-80% of expected base load; remainder floats | Balanced | Stable base load; match blocks to the load shape (round-the-clock for base, on-peak only for production-hours load) |
| Layered (tranche) purchasing | Buy 20-25% tranches over 12-24 months before delivery | Averages timing risk | Default for most buyers; removes the "did we lock at the top" problem |

Decide in order:
1. **Variance tolerance.** If a variance above 5% of budget triggers management review, lean fixed. If 15-20% is absorbable, index or block-and-index is viable. Typical landing zone: 60-80% hedged, 20-40% index; material-input manufacturers lean more hedged than office portfolios.
2. **Price cycle.** Forwards in the bottom third of the 5-year range: accelerate tranches. Top third: slow down and keep index exposure. Unsure: stay on the layering schedule. Never try to call the bottom.
3. **Tenor.** At 12 months fixed vs index matters little. At 36+ months the fixed premium compounds; prefer hybrid or layered.
4. **Load factor.** Above 0.75 flat blocks; below 0.50 shaped or time-of-use products.

Risk tools beyond layering: swaps, options (a put or cap on index exposure costs a few currency units per MWh but removes the extreme-tail case), weather-linked instruments (most buyers hold a budget reserve instead). Never go into a known extreme-weather season unhedged on an index contract without a price cap.

## Demand-charge management
- **Peak identification:** top 10 intervals per month, root cause, time of day.
- **Load shifting:** a 500 kW load moved off-peak saves 500 x demand rate per month plus the energy differential.
- **Peak shaving with batteries:** capital cost is large; payback on demand savings alone is often 9-13 years. Stack demand savings, time-of-use arbitrage, capacity-tag reduction and demand-response payments; stacked payback often falls to 5-7 years.
- **Demand response:** programs pay for curtailment during grid stress; revenue for 1 MW of capability ranges widely by program and dispatch count.
- **Power factor correction** where the tariff penalizes low power factor.

ROI rule: compute current demand charges (peak kW x rate x 12), estimate achievable reduction, value it across all applicable components, then judge: stacked payback under 5 years justified, 5-8 marginal and capital-dependent, over 8 only with a sustainability mandate. Beware: on-site solar lowers average use but often not the peak, and can shrink a demand-response baseline.

## Renewable procurement
| Instrument | What it is | Key risks |
|---|---|---|
| Physical PPA | Direct purchase of project output at a fixed price for 10-25 years, energy plus certificates | Basis (node vs load zone), curtailment, shape (solar produces when the sun shines) |
| Virtual (financial) PPA | Contract for differences against the settlement price; supply stays with your retail supplier; you receive certificates | Basis, negative-price settlements, mark-to-market accounting, treasury and credit approval |
| Unbundled certificates | Attributes bought separately; cheapest claim | Weaker additionality; increasing scrutiny under market-based Scope 2 rules |
| On-site generation | Rooftop or ground-mount solar, combined heat and power | Net-metering policy changes, interconnection cost, site lease, lower demand-response baseline |

PPA checklist before committing:
1. Strike vs forward curve for the full tenor, including a scenario where wholesale prices fall below the strike from renewable build-out.
2. Basis risk: require 5+ years of historical node-to-load-zone spreads; congestion can create a persistent multi-unit spread that erodes value.
3. Curtailment: negotiate a cap or a settlement that does not penalize grid-operator curtailment.
4. Negative-price intervals: check whether you owe the developer the difference.
5. Credit: letters of credit or guarantees can tie up a sizeable share of notional; add their cost.
6. Report risk-adjusted NPV with high and low gas-price scenarios to finance.

Scope 2 reporting: report both location-based (average grid factor) and market-based (reflects your instruments). Procurement data also feeds climate disclosure questionnaires; long fossil-heavy commitments can conflict with science-based targets.

## Escalation triggers
| Trigger | Action | Timeline |
|---|---|---|
| Wholesale price above 2x budget assumption for 5+ consecutive days | Notify finance, review hedge position, consider emergency fixed purchase | 24 h |
| Supplier credit downgrade below investment grade | Review termination provisions, line up replacement | 48 h |
| Rate case with more than 10% proposed increase | Engage regulatory counsel, evaluate intervention | 1 week |
| Peak exceeds ratchet threshold by more than 15% | Root cause with operations, model billing impact | 24 h |
| Certificate delivery short by more than 10% | Notice of default per contract, replacement purchase | 5 business days |
| Capacity tag up more than 20% year on year | Analyze coincident-peak intervals, build peak response plan | 2 weeks |
| Regulation threatens contract enforceability | Legal review, force majeure assessment | 48 h |

Large exposure (above roughly 500k) or commitments beyond 5 years go to the CFO.

## Key performance indicators (monthly, reviewed quarterly)
| Metric | Target | Red flag |
|---|---|---|
| Weighted average energy cost vs budget | within +/-5% | above 10% |
| Execution price vs forward curve at execution | within 3% | above 8% premium |
| Demand charges share of bill (manufacturing) | under 25% | above 35% |
| Peak demand vs prior year, weather-normalized | flat or falling | up more than 10% |
| Contract renewal signed before expiry | 90+ days | under 30 days |
| Capacity tag trend | flat or falling | up more than 15% |
| Budget forecast accuracy | within +/-7% | above 12% miss |

## Verification
- Every bill component has a computed share and a named lever or an explicit "no lever".
- Load factor and top-10 peak list are computed from data, not assumed.
- Any recommended structure states the hedge ratio, tranche calendar, and modeled worst-case variance against budget.
- Savings claims show the baseline, the stacked value components, and payback, with the ratchet and tariff checked.
- Assumptions that came from the user (prices, tariffs, tenor) are listed separately from market facts you could not verify.

## Pitfalls
- Optimizing the blended rate and missing that demand or capacity is the real cost driver.
- Locking all volume at one date; ignoring that delivery and rider charges flow through a "fixed" supply contract.
- Forgetting the ratchet, or a capacity-tag spike from running backup generation during system-peak hours.
- Signing a long PPA on strike-vs-forward alone without basis, curtailment and negative-price analysis.
- Treating unbundled certificates as equivalent to additional generation.
- Presenting a hedge as risk-free; state what residual exposure remains.

## Edge cases
- Extreme-weather price spike: index customers face single-week bills many times normal; the lesson is a cap or financial hedge, not avoiding index pricing.
- Virtual PPA in a congested zone with persistent negative settlements.
- Rate case filed mid-contract: delivery charges rise despite a fixed supply price.
- Re-regulation proposals after a spike: competitively procured contracts may be voided.
- Negative wholesale prices at the generator node during high wind or solar output.
