---
name: job-offer-decision
description: "Candidate-side final stage: compare multiple job offers by total compensation, monetize benefits and perks, weighted decision matrix, offer red flags, reference list and reference check prep. İş teklifi karşılaştırma, toplam ücret, hangi teklif, referans kontrolü."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Job offer decision

Compare job offers on total compensation and on what money does not capture, reach a reasoned choice the candidate owns, list what to clarify or negotiate before signing, and prepare references for the final check.

## When to use

- Two or more offers to compare, or one offer against staying in the current job.
- One offer to evaluate in full: what it is worth per year, what is missing, what looks wrong.
- Putting a value on equity, benefits and perks; separating year 1 from ongoing pay.
- Building a weighted decision matrix and a recommendation from the candidate's own priorities.
- Final-stage references: choosing referees, asking permission, briefing them, anticipating reference-check questions. Load [references/referans-kontrolu.md](references/referans-kontrolu.md).

## When not to use

| The user wants | Use instead |
|---|---|
| Writing or tailoring a resume, ATS check | `resume-workshop` |
| Employer-side pay bands, offer budgets, pay equity | `people-strategy-planning` |
| Employer-side offer letter, interview kit or onboarding documents | `hr-operations-partner` |
| Legal review of the employment contract wording (non-compete, IP assignment, termination clauses) | `contract-review`; this skill only flags the clause as something to check |
| Asking the current manager for a raise or handling a counteroffer conversation | `difficult-conversations-feedback` |
| Personal tax, investment or legal advice | A qualified advisor; this skill gives a structured comparison, not advice |

## Requirements

- No external service, network access or paid tool.
- Optional: `python3` (standard library only) for `scripts/offer_calc.py`, which computes totals and the weighted matrix deterministically.

## Steps

1. **Collect every offer in writing.** For each offer gather, in one currency, gross and annual:
   - Cash: base salary, signing bonus, target bonus (% and past actual payout), commission or on-target earnings split, relocation.
   - Equity: type (RSUs or options), number of units, strike price for options, latest stated value per share, vesting schedule and cliff, refresh grant policy, post-departure exercise window.
   - Benefits: retirement contribution match (% and cap), employer share of health insurance, other insurance (life, disability), health savings or flexible spending contributions, allowances.
   - Perks: paid leave days, remote or hybrid terms, learning budget, equipment or home-office stipend, meals or fitness if the candidate would otherwise pay.
   - Terms: title and level, start date, location, probation, notice period, non-compete or non-solicit, response deadline.
   Mark every item that exists only verbally. When the comparison is against staying, treat the current job as an offer and include its unvested equity and expected raise.
2. **Compute total compensation for each offer.** Use these rules, then run the script or show the arithmetic line by line.

   | Component | Annual value |
   |---|---|
   | Base | as stated |
   | Target bonus | base x target % (use the past actual payout rate if it is known to differ) |
   | Commission | expected, not maximum |
   | Signing bonus, relocation | year 1 only |
   | RSUs | units x current value per share / vesting years |
   | Options | units x (current value per share - strike) / vesting years; intrinsic value only, 0 if underwater |
   | Retirement match | base x match % (respect the plan cap) |
   | Health and other insurance | employer-paid portion |
   | Extra paid leave | (offer days - baseline days) x (base / working days per year, about 260) |
   | Remote work | commute, meal and other savings per year |
   | Learning budget, stipends | annual amount |

   Report **year 1 total** (includes one-time items) and **ongoing total** (excludes them) separately. Show equity at face value and, for anything not freely sellable, at a risk-adjusted value (see "Equity, tax and liquidity").

   ```
   OFFER A                          Year 1      Ongoing
   Base                            150,000     150,000
   Signing bonus                    25,000           -
   Target bonus (15%)               22,500      22,500
   Equity (200,000 RSUs / 4 yrs)    50,000      50,000
   Retirement match (4%)             6,000       6,000
   Health insurance (employer)      15,000      15,000
   Health savings contribution       1,000       1,000
   Extra leave (10 days x 576.92)    5,769       5,769
   Remote work savings               3,000       3,000
   Learning budget                   2,000       2,000
   TOTAL                           280,269     255,269
   ```
3. **Lay the offers side by side** with a difference column (see "Output template"). Call out where the base-salary ranking and the total-compensation ranking disagree.
4. **Score the non-monetary factors** 1-10 per offer, each score with one line of evidence (interview notes, conversations with the team, employee review platforms and public records):
   - **Career growth**: learning, value of the name on a future resume, promotion track, scope, a manager who develops people. Average the sub-scores.
   - **Work-life**: expected hours, remote flexibility, whether leave is actually taken, on-call, travel, commute.
   - **Team and culture**: manager quality (weigh this heavily), team health, culture and values fit, inclusion, stability and growth of the company.
   - **Risk**: funding runway, market position and trajectory, equity that could be worth zero, stability of the role, severance policy.
5. **Build the weighted decision matrix.** Ask the candidate to set the weights **before** scoring, summing to 100. Example weights: total compensation 25, career growth 25, work-life 20, team and culture 20, location and commute 10.
   ```
   Offer A: 7x0.25 + 7x0.25 + 8x0.20 + 9x0.20 + 8x0.10 = 7.70
   Offer B: 8x0.25 + 8x0.25 + 6x0.20 + 7x0.20 + 5x0.10 = 7.10
   ```
   If the top two are within about 0.5, call it a close call and show which single weight change would flip the order.
6. **Run the four self-tests** and record the answers next to the matrix:
   - **Regret**: Which offer excites me more? Which would I regret not taking? Which fits my 5-year goals?
   - **Monday morning**: Which job do I want to wake up for? Which team do I want to work with? Which problems do I want to solve?
   - **Learning**: Where will I grow more? Which skills will I build? Which looks better on my resume in 3 years?
   - **Risk**: What is the downside of each? Which failure would I regret more? What is my backup plan for each?
   If the gut answer contradicts the matrix, revisit the weights rather than the scores: the weights were probably wrong.
7. **Check red flags** (list below) and turn each one into a question for that company.
8. **List what to clarify and what to negotiate.** Clarify every verbal-only item and every red flag in writing. Negotiation levers: base, signing bonus (to offset a forfeited bonus or unvested equity), equity amount, start date, title or level, remote terms, extra leave, learning budget, relocation. Ground each ask in true facts, such as a competing offer's real numbers. Never invent a competing offer or inflate current pay.
9. **References.** If the process is at the reference stage, load [references/referans-kontrolu.md](references/referans-kontrolu.md) and prepare the list, permission requests and briefings.
10. **Write the comparison** with the output template. The recommendation follows the candidate's stated priorities and says what would change it; the decision stays with the candidate.

## Red flags

In the offer:
- Vague bonus language ("up to 20%") with no payout history.
- Equity with no realistic path to liquidity.
- High base but no equity at an early-stage company, when equity was presented as part of the deal.
- Vesting cliff longer than 1 year.
- No acceleration on change of control (common below executive level; ask rather than assume).
- Broad non-compete or non-solicit restrictions (enforceability depends on jurisdiction).
- Verbal promises that are not in the written offer.

About the company:
- High turnover visible on professional networks or employee review platforms.
- Recent layoffs or repeated reorganizations.
- A manager who seemed disengaged in interviews.
- Recurring themes in negative employee reviews.
- Funding concerns or no clear path to profitability.

About the role:
- Vague responsibilities, or a role that changed during the interviews.
- An unclear or worrying reason the position is open.
- No growth path discussed.
- Unrealistic expectations set in interviews.

Typical clarifying questions: actual bonus payout over the last two years; fully diluted share count (to turn units into an ownership %); latest valuation and next financing plans; refresh grant policy; exercise window after leaving; when benefits start and the employer's share; how much leave people actually take; remote terms in writing; on-call and travel load; severance policy; promotion and review cycle; why the role is open; team turnover in the last year.

## Equity, tax and liquidity

- This is a structured comparison, not personal tax, legal or investment advice. Point the candidate to a qualified advisor for those.
- **Liquidity**: shares of a private company may not be sellable for years, or ever. Ask about buybacks, secondary sales and the expected exit timeline.
- **Dilution**: future financing rounds reduce the ownership percentage; units without the fully diluted share count say little.
- **Price basis**: a preferred-share price from a financing round usually overstates the value of common shares or options.
- **Tax**: when and how equity is taxed depends on the jurisdiction and the equity type. Vesting or exercise can create a tax bill before any cash arrives. Compare pre-tax and say so.
- **Exercise window**: a short window after leaving can force a costly exercise or forfeiture.
- **Risk adjustment**: show equity at face value and at a risk-adjusted value. The discount is the candidate's judgment, from 0% for freely tradable public-company shares to much larger for early-stage private options. State the discount used.

## Output template

```markdown
# JOB OFFER COMPARISON

## Offers being compared
- Offer A: [role] at [company]
- Offer B: [role] at [company]

## Total compensation
| Component | Offer A | Offer B | Difference |
|---|---|---|---|
| Base | | | |
| Bonus (target) | | | |
| Equity (annual, face / risk-adjusted) | | | |
| Benefits | | | |
| Perks (monetized) | | | |
| Year 1 total | | | |
| Ongoing total | | | |

Verbal-only items: [list]

## Non-monetary comparison
| Factor | Offer A | Offer B | Evidence |
|---|---|---|---|
| Career growth | x/10 | x/10 | |
| Work-life | x/10 | x/10 | |
| Team and culture | x/10 | x/10 | |
| Risk (10 = lowest risk) | x/10 | x/10 | |

## Weighted analysis
Weights (set before scoring): [...]
- Offer A: x.xx
- Offer B: x.xx
Close call? [yes/no; which weight change flips it]

## Self-tests
Regret / Monday morning / Learning / Risk: [answers]

## Key differences
1. [...]
2. [...]
3. [...]

## Recommendation
Based on the stated priorities [X, Y, Z], Offer [A/B] looks stronger because:
- [...]
What would change this: [...]

## Clarify before deciding
- [ ] [question for company A]
- [ ] [question for company B]

## Negotiation opportunities
- [lever, the true fact it rests on, the ask]

Note: not personal tax, legal or investment advice.
```

## Verification

- Recompute every total deterministically and compare with the report:
  ```
  python3 scripts/offer_calc.py offers.json
  python3 scripts/offer_calc.py offers.json --json
  ```
  The input format is documented at the top of the script; `references/offers-example.json` is a worked input. Script self-test: `python3 -m unittest discover -s tests` from the skill folder.
- Year 1 and ongoing totals are both shown; one-time items appear only in year 1.
- Weights sum to 100 and were set before scoring; every score has a line of evidence.
- Every number traces to the written offer or to the candidate's own statement; verbal-only items are flagged.
- Comparison checklist, all yes or explained:
  - [ ] Total compensation, not just base
  - [ ] Equity at a realistic value, discount stated
  - [ ] Benefits valued
  - [ ] Tax effect noted (not calculated as advice)
  - [ ] Non-monetary factors weighted
  - [ ] Career growth assessed
  - [ ] Team and manager quality assessed
  - [ ] Company stability and risk checked
  - [ ] Aligned with the candidate's priorities
  - [ ] Gut-checked with the self-tests

## Pitfalls

- Comparing base salary only, or treating "up to" bonuses as guaranteed.
- Counting the signing bonus in the ongoing total.
- Valuing private-company options at the preferred-share price as if they were cash.
- Setting weights after seeing the scores, which only rationalizes a choice already made.
- Valuing "unlimited" leave as unlimited; use the days people there actually take.
- Ignoring location differences: commute time and cost of living change what a salary is worth.
- Relying on verbal promises that never reach the written offer.
- Presenting the matrix result as the decision. It structures the choice; the candidate makes it.
- Sharing a referee's contact details without asking them first, each time.

## References

- [references/referans-kontrolu.md](references/referans-kontrolu.md): choosing references, permission and briefing templates, reference-check questions, the rehire question, timing by stage, difficult situations.
- [references/offers-example.json](references/offers-example.json): example input for `scripts/offer_calc.py`.
