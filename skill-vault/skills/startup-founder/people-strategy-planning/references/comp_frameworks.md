# Compensation frameworks

Comp philosophy, salary bands, compa-ratio, equity, total comp, raise and promotion cycle, pay equity audit. All amounts are in the user's currency and come from the user's market data; tables below show structure and ratios, not market prices.

## Contents

1. Comp philosophy: the five decisions
2. Salary bands: construction
3. Compa-ratio and band placement
4. Equity frameworks
5. Total comp modeling
6. Raise, promotion and off-cycle process
7. Pay equity audit

---

## 1. Comp philosophy: the five decisions

Decide the philosophy before building bands. An ambiguous philosophy produces pay equity disputes and erodes trust.

**1. Target market percentile**
- **P25 (below market):** viable only with an exceptional mission, equity or growth story. Flight risk rises after about 18 months.
- **P50 (median):** the common default for venture-stage companies. Competitive without a premium.
- **P75 (above market):** premium talent strategy for high-margin or talent-intensive businesses.
- **P90+:** reserved for a few scarce functions where the company competes with the top of the market.

Common hybrid: P50 base plus above-market equity, landing total comp around P65-P75.

**2. Components of the total package**, each defined explicitly:
- Base salary (cash, benchmarked)
- Variable pay or bonus (share of base, and the criteria it depends on)
- Equity (instrument, vesting schedule, refresh cadence)
- Benefits (health, retirement, paid time off)
- Learning and development budget
- Remote or location allowances

**3. Are bands visible internally?** Recommended: yes. Transparency reduces equity complaints, builds trust and forces clean bands. Check `{{Jurisdiction}}` pay transparency rules; some require ranges in job ads or on request.

**4. Band refresh cadence.** At least annually; every 6 months for functions in a hot market.

**5. Individual negotiation policy**
- **Fixed bands, no negotiation:** simple and fair, loses some candidates.
- **Band range with manager discretion:** most common; needs calibration guardrails.
- **Individual negotiation within the band:** flexible; creates pay equity drift over time.

---

## 2. Salary bands: construction

### Step 1: define levels

IC track (adapt names to the company):

| Level | Title example | Scope |
|---|---|---|
| L1 | Junior / Associate | Execution with guidance |
| L2 | Mid-level | Independent execution |
| L3 | Senior | Leads workstreams, mentors L1-L2 |
| L4 | Staff / Principal | Cross-team leadership |
| L5 | Distinguished / Fellow | Company-wide direction |

Management track:

| Level | Title | Scope |
|---|---|---|
| M1 | Manager | Team of 4-8 ICs |
| M2 | Senior Manager | Manager of managers or a larger team |
| M3 | Director | Function or large org |
| M4 | VP | Business unit or company-wide |
| M5 | Executive | Executive team |

### Step 2: gather market data

Source types, roughly by quality:
1. Commercial salary surveys (paid, optional; worth it once the company is large enough to need defensible bands).
2. Peer benchmarking data from equity-management or payroll platforms the company already uses.
3. Large crowd-sourced compensation datasets (good for some technical roles, self-reported).
4. Job-board and professional-network salary pages (broad, less precise for small companies).
5. Offer data: what candidates bring from other offers; a real-time signal.

Pull P25, P50, P75 and P90 for each role x level x location zone, and record the source and date.

### Step 3: set the band structure

**Band width (range within a level):**
- IC bands: 80-120% of midpoint (plus or minus 20%).
- Manager bands: 85-115% of midpoint.
- Wider bands leave room for differentiation; narrower bands limit pay equity drift.

**Overlap between adjacent levels:**
- 10-20% overlap is normal (top of L2 overlaps bottom of L3).
- More than 30%: levels are too close together.
- No overlap: promotions jump too far (compression risk).

**Illustrative structure** (index: L2 midpoint = 100; replace with market data):

| Level | Min | Midpoint | Max |
|---|---|---|---|
| L1 | 67 | 78 | 93 |
| L2 | 85 | 100 | 119 |
| L3 | 111 | 130 | 152 |
| L4 | 144 | 167 | 193 |
| M1 | 130 | 152 | 174 |
| M2 | 159 | 185 | 211 |
| M3 | 189 | 222 | 256 |

Geographic differentials come from the market data per location zone; do not apply a fixed percentage from another market.

---

## 3. Compa-ratio and band placement

**Compa-ratio = employee salary / band midpoint**

| Compa-ratio | Interpretation |
|---|---|
| < 0.85 | Below range: immediate risk |
| 0.85-0.95 | Developing in role |
| 0.95-1.05 | Fully performing (target zone) |
| 1.05-1.15 | Senior or expert in role |
| > 1.15 | Above range: review |

Run the audit quarterly. Flag anyone below 0.85 (flight risk) or above 1.15 (paid above level, or ready for promotion). `scripts/comp_benchmarker.py` computes compa-ratio, band position and these flags.

---

## 4. Equity frameworks

### Instrument basics

- **Options vs. shares:** many jurisdictions distinguish tax-advantaged employee options from non-qualified options and from restricted shares or units. Names, holding periods and tax treatment are jurisdiction specific; confirm with a tax adviser in `{{Jurisdiction}}`.
- **Strike price:** set at the independently assessed fair value of a share at grant ("equity fair value"). Early employees benefit from a low strike.
- **Vesting:** 4-year vest with a 1-year cliff is the common default; a 6-month cliff is a faster variant. A 1-year cliff means nothing vests until month 12, then monthly or quarterly.
- **Post-termination exercise window:** 90 days is common and often too short for employees who cannot afford to exercise. A 1-5 year window (or until a liquidity event) is an employee-friendly differentiator.

### Grant ranges by stage and level

Share of fully diluted shares at grant. Indicative venture-market ranges; they vary significantly by market, stage and funding.

**Seed:**

| Role | Equity % |
|---|---|
| Co-founder | 20-40% |
| First engineering hire | 0.5-1.5% |
| First non-technical executive hire | 0.25-0.75% |
| IC (L2-L3) | 0.1-0.4% |
| IC (L3-L4) | 0.2-0.6% |

**Series A:**

| Role | Equity % |
|---|---|
| VP / head of function | 0.3-0.75% |
| Director | 0.1-0.3% |
| Senior IC (L3) | 0.05-0.15% |
| Mid IC (L2) | 0.02-0.08% |
| Junior IC (L1) | 0.01-0.05% |

**Series B:**

| Role | Equity % |
|---|---|
| VP / head of function | 0.1-0.3% |
| Director | 0.05-0.15% |
| Senior IC (L3) | 0.02-0.07% |
| Mid IC (L2) | 0.01-0.03% |

From Series B on, grants are usually expressed as a value (units x current equity fair value). Model dilution in the cap table, not in this skill.

### Equity refresh program

Employees hired at Series A on 4-year vesting are fully vested by the time later rounds close: no unvested equity means no retention hook.

When to refresh:
- After each significant funding round.
- Annually for high performers (top ~20%).
- On promotion (top-up to the new level).
- Counter-offers, sparingly: it signals the original offer was low.

Refresh models:
1. **Anniversary grant:** annual, cliff-free refresh for everyone above a performance threshold.
2. **Evergreen:** refresh yearly so each employee always has 2-3 years left to vest.
3. **Event-based:** tied to promotion, funding or the annual review.

Every refresh dilutes existing holders. Track pool usage quarterly and replenish the pool before it drops below 10-12% of fully diluted shares.

---

## 5. Total comp modeling

```
Total compensation = base salary
                   + target bonus
                   + annualized equity value
                   + employer-paid benefits
                   + allowances (home office, internet, learning, commuting)

Annualized equity value = (units x max(0, equity fair value - strike)) / remaining vesting years
```

Worked example: 10,000 options, strike 2, current fair value 8, 4-year vest. Intrinsic value 10,000 x (8 - 2) = 60,000; annualized 15,000. With a base of 150,000 the total before benefits is 165,000.

For recruiting you may also show value at the last financing round price, but state clearly that it is not fair value and that options can end up worthless.

**Benefits valuation.** Benefits are often undervalued in offers. Quantify the employer cost per year for each: health cover (employee and family tiers), retirement contribution or match, learning budget, home office or equipment stipend, meal or transport allowances. Use the company's actual costs; add them to the total comp statement.

---

## 6. Raise, promotion and off-cycle process

### Annual review cycle (align to the fiscal year)

Example for a calendar fiscal year:
- Month 10-11: refresh market data, update bands.
- Month 11-12: managers submit merit recommendations.
- Month 12-1: calibration and approvals.
- Month 1-2: new salaries and equity grants take effect.

**Budget pools, kept separate:**
- **Merit budget** (performance raises): typically 3-5% of payroll; adjust for local inflation and market movement.
- **Market adjustment budget** (fixing below-band pay): separate from merit; skipping it causes attrition.
- **Promotion budget:** separate; promotions must not be funded from the merit pool.

### Merit guidelines

| Rating | Merit increase |
|---|---|
| 5 Exceptional | 8-15% |
| 4 Exceeds | 5-8% |
| 3 Meets | 2-4% |
| 2 Needs improvement | 0-1% |
| 1 Underperforming | 0% (improvement plan active) |

A high performer already high in the band gets a smaller increase than one at the midpoint.

### Compa-ratio adjustment matrix

| Rating \ Compa-ratio | < 0.90 | 0.90-1.00 | 1.00-1.10 | > 1.10 |
|---|---|---|---|---|
| Exceptional (5) | 12-15% | 8-12% | 5-8% | 3-5% |
| Exceeds (4) | 8-12% | 5-8% | 3-5% | 1-3% |
| Meets (3) | 5-8% | 3-5% | 2-3% | 0-2% |
| Needs improvement (2) | 0-2% | 0-1% | 0% | 0% |

### Promotion vs. merit

Funding promotions from the merit budget forces a choice between rewarding performance and recognizing a level change. Keep them separate.

Promotion increases:
- One level (L2 to L3): 10-20%, new equity grant.
- Two levels (rare): 20-35%, new equity grant at the new level.
- IC to manager (to M1): 15-25%, new equity grant.

Promotion process:
1. Manager nominates with a written case against the career ladder.
2. A cross-functional calibration committee reviews.
3. The people team validates against the band; no off-band exception without head-of-people sign-off.
4. The employee hears before the review meeting, never as a surprise in it.

### Off-cycle adjustments

When: counter-offer situations; market intelligence shows a role is underpaid; new data shows a role is under-benchmarked; the equity audit finds an unexplained gap.

Counter-offer options:
1. **Match:** signals underpay and sets a precedent.
2. **Partial match:** "we can go to the top of your band"; cleaner.
3. **Decline:** accept the attrition and fix the band for the next hire.

Rule: frequent counter-offer conversations mean the bands are stale. Fix the bands.

---

## 7. Pay equity audit

Run annually; treat it as mandatory once the company has several people per level and function.

**What to audit** (only attributes that are lawful to collect and process in `{{Jurisdiction}}`, with the legal basis documented):
- Pay gap by gender within each level and function.
- Pay gap by other protected characteristics where lawful (for example ethnicity).
- Compa-ratio distribution across groups.
- Time to promotion by group.

**Method:**
1. Pull level, function, location zone, salary, tenure, performance rating and the group attributes.
2. Screen with average compa-ratio per group (`scripts/comp_benchmarker.py`); groups below 5 people are not interpretable.
3. Run a regression of salary on level, function, zone, tenure and performance; the unexplained gap after controls is the problem to fix.
4. Flag and remediate within the same review cycle.

**Legal exposure:** in many jurisdictions a documented gap without a remediation plan is a litigation risk. The audit records intent; remediation closes the risk. Some jurisdictions require gap reporting; check `{{Jurisdiction}}`.

**Remediation budget:** set aside 0.5-1% of payroll a year for equity adjustments; done well, it shrinks over time.

**Data handling:** the roster is personal data and the group attributes are often special-category data. Process locally, restrict access, share only aggregates, and delete working copies after the cycle.
