# Team composition and headcount budget

Team structure by stage, option pool sizing and its effect on founders, fully loaded cost, full-time vs. contractor, hiring and ramp timelines, and the headcount budget formula. Salary levels are never taken from here: ask the user for market data in their currency and location.

## Contents

1. Team structure by stage
2. Option pool sizing and pre-money dilution
3. Fully loaded cost
4. Full-time vs. contractor
5. Hiring timeline and ramp buffer
6. Headcount budget formula

---

## 1. Team structure by stage

| Stage | Team size | Core roles | Focus |
|---|---|---|---|
| Pre-seed | 2-5 | Founders (product, engineering, business); first engineer if needed; design and marketing as contractors | Build and validate product-market fit |
| Seed | 5-15 | Engineering lead + 2-3 engineers; first sales or business development hire; product manager; marketing or growth lead | Scale the product, prove repeatable sales |
| Series A | 15-50 | Department build-out (below) | Scale revenue, build repeatable processes |

**Series A department mix (indicative share of headcount):**

| Department | Share | Typical size at 15-50 people |
|---|---|---|
| Engineering | ~40% | 6-20 |
| Sales and marketing | ~30% | 5-15 |
| Customer success | ~10% | 2-5 |
| G&A (finance, people, operations) | ~10% | 2-5 |
| Product (incl. design) | ~10% | 2-5 |

Role build-out by function and stage:

| Function | Pre-seed | Seed | Series A |
|---|---|---|---|
| Engineering | Founders write code; 0-1 contract developers | Engineering lead, 2-3 full-stack engineers, 1 specialist | Head of engineering, 2-3 senior, 3-5 mid-level, 1-2 junior engineers, 1 infrastructure engineer |
| Sales and marketing | Founders sell; contract marketing help | First sales hire or head of sales, marketing or growth lead, a business development rep if B2B | Head of sales, 3-5 account executives, 2-3 development reps, marketing manager, content or demand generation |
| Product | Founder leads product | First product manager, contract designer | Head of product, 1-2 PMs, product designer, user researcher (optional) |
| Customer success | Founders handle support | First customer success hire (optional) | Customer success manager, 2-4 representatives, technical support engineer |
| G&A | Contract accounting and legal | Operations manager, fractional finance lead | Finance lead, recruiter, office manager or executive assistant |

---

## 2. Option pool sizing and pre-money dilution

**Pool by round (indicative):**
- Pre-seed: reserve 10-15%.
- Seed: top up 10-15%.
- Series A: top up 10-15%.
- Series B and later: 5-10% per round.

Founders: typically 4-year vesting with a 1-year cliff.

**Why the pool matters to founders:** investors often require the pool to be created or topped up *before* their money comes in, so it dilutes only existing holders.

Worked example (any currency):
```
Pre-money valuation            10.0M
New investment                  5.0M
Post-money valuation           15.0M   -> investor owns 5 / 15 = 33.3%
Required pool (post-money)     15%     -> 0.15 x 15.0M = 2.25M of value

Pool carved out of the pre-money:
  Effective pre-money for existing holders = 10.0M - 2.25M = 7.75M
  Existing holders own 7.75 / 15.0 = 51.7% after the round
Pool created after the round instead:
  Existing holders own 10.0 / 15.0 = 66.7% before the pool, 66.7% x 0.85 = 56.7% after
```
Size the pool to the actual hiring plan for the next 18-24 months (sum the planned grants) rather than accepting a round number; an oversized pre-money pool is a hidden valuation cut. Detailed cap table and dilution modeling belongs to the financial-modeling skill.

---

## 3. Fully loaded cost

```
Fully loaded annual cost = base salary
                         + target variable pay
                         + employer payroll taxes and social charges
                         + employer-paid benefits (health, retirement, other)
                         + per-head overhead (workspace, equipment, software, onboarding)
Loading multiplier       = fully loaded annual cost / base salary
```

- Derive the multiplier from the user's own payroll and market data for each country; it differs widely between jurisdictions and between salary levels (some charges are capped).
- Equity is a cost to shareholders (dilution), not cash; show it separately from the cash budget.
- One-time costs (agency fees, relocation, sign-on bonus, equipment) belong to the first year, not to the recurring run rate.

`scripts/hiring_plan_modeler.py` takes `employer_tax_rate` and `overhead_rate` as inputs and lists any it had to assume.

---

## 4. Full-time vs. contractor

**Use full-time for:**
- Core product development.
- Revenue-generating roles (sales).
- Mission-critical operations.
- Roles that hold institutional knowledge.

**Use contractors for:**
- Specialized short-term needs (legal, accounting).
- Variable workload (design, campaigns).
- Skills outside the core competency.
- Testing a role before a permanent hire.
- Entering a new geography before setting up a local entity.

**Cost comparison method:**
```
Full-time effective hourly cost = fully loaded annual cost / productive hours per year
Productive hours = contracted hours - paid leave - public holidays - training and admin time
Compare with the contractor's hourly or daily rate (contractors carry their own taxes, benefits and idle time).
```
Contractor rates are higher per hour but carry no benefits or overhead and scale up or down easily; full-time staff cost less per productive hour at steady utilization and build long-term capability. Check `{{Jurisdiction}}` rules on contractor classification: misclassifying an employee as a contractor creates tax and labor liabilities.

---

## 5. Hiring timeline and ramp buffer

**Role opening to signed hire (indicative):**

| Level | Time to hire | Time to full productivity |
|---|---|---|
| Junior | 6-8 weeks | 4-6 months |
| Mid-level | 8-12 weeks | 2-4 months |
| Senior | 12-16 weeks | 1-3 months |
| Executive | 16-24 weeks | 3-6 months |

Add notice periods where they apply; in some jurisdictions they add 1-3 months between signature and start.

**Planning buffer:** add 2-3 months to every hiring plan.

Example: an engineer must be productive by 1 September.
- Ramp of 2 months: start date 1 July.
- Hiring time of 12 weeks: open the role by early April (earlier if the candidate has a notice period).

---

## 6. Headcount budget formula

```
Headcount budget (year) = Σ over roles ( role count × fully loaded annual cost × share of the year employed )
                        + one-time hiring costs in that year
```

Example (fully loaded costs from the user's data, any currency):
```
3 engineers    × 202K × 100% (start of year)   = 606K
2 account execs × 230K × 75%  (start in Q2)     = 345K
1 product mgr   × 162K × 100%                   = 162K
Agency fee for 1 account exec                   =  20K
Total                                           = 1,133K
```
`scripts/hiring_plan_modeler.py` computes the same budget per calendar year from start quarters (a hire starting in quarter q counts (5 - q) / 4 of the year) and carries the full annual cost into later years of a multi-year plan.
