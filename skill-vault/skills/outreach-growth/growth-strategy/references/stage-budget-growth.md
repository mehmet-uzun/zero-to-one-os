# Funding stage, budget, growth shape, measurement, team

Used by plan sections 3, 8, 10, 11 and 13.

## Funding-stage capability lock

Tie every recommendation to a budget tier so the plan stays executable today and shows what each round of capital buys. State the current tier in section 3, mark tier-dependent moves ("paid layer: held until tier 2"), and name the active tier per quarter in section 10.

| Tier | Paid acquisition / month | Tooling / month | Headcount | Capability |
|---|---|---|---|---|
| 1 Pre-seed or bootstrapped | 0 | about 500-2,000 | founders, maybe 1-2 multipurpose hires | organic only: search content, store organic, founder-led social, events, word of mouth, ambassadors with inbound interest, founder-led PR; no hires unlocked |
| 2 After first funding | 5-15K test budget | 1-3K | first dedicated marketer (lifecycle plus content, or growth if heavy paid) | adds paid pilots, press push with the announcement, first structured launch |
| 3 Deployment | 20-50K | 2-5K | designer (possibly fractional), second marketer | paid across 2-3 channels, brand-aligned creative velocity, all lifecycle flows live, weekly content cadence |
| 4 Growth round | 50-150K | 5-10K | performance lead, content lead, permanent designer; maybe PR firm or international manager | scaled paid, brand campaigns, attribution, international consideration, vertical expansion |
| 5 Later | 150K+ | 10-25K | 10+ org: head of marketing, brand, growth and content teams, regional leads | industry-scale campaigns, PR partnerships, media acquisitions, category-level sponsorships |

Strategy ownership shifts as tiers rise: from hands-on strategist plus execution, to strategy plus operations oversight, to a permanent head hiring dedicated owners.

Adjust by category:

- Consumer apps: higher paid floor (need install-cost statistics to read CAC; tier 2 effectively 10-20K).
- B2B software: lower paid floor (signal at 3-5K); more weight on content and sales enablement; often a sales hire before a content hire.
- Hybrid hardware plus software: hardware revenue can self-fund some marketing; track blended CAC across both; storefront optimization is a cheap tier-1 lever.
- Deep-tech, scientific, clinical: PR, investor marketing, conference speaking and publishing outweigh paid; tier 1 can produce real traction.
- Marketplace: each side has its own funnel and budget; supply often dominates early, demand later.
- Open source and developer tools: developer relations, community and content beat paid; paid often waits until a growth round.

Tier-skip cases (notable founder, hardware with a press moment, B2B after signed contracts) must be named explicitly rather than forced onto the ladder.

Typical tier-1 tooling lines: lifecycle e-mail platform (100-500), free web analytics, billing fees, a notes tool, a search tool (130-400), a social scheduler (10-40), a link tracker (0-40), misc (200-500); total roughly 500-1,700 per month with zero paid.

When a founder asks for a move that needs a later tier: name the requirement and the timing ("tier 2 move, requires 10K+ a month of paid, unlocks after funding per section 10"); do not refuse, frame the timing. If over-funded for the stage: do not pad to match; recommend work the funnel state supports, and invest in compounding assets rather than scale.

## Setting the budget (pick one method, show the arithmetic)

Method 1, revenue-based (direction: budget to revenue goal). Choose the posture, then forecast.

| Posture | % of ARR | Use when |
|---|---|---|
| Conservative | 5% | established, profit-focused, bootstrapped |
| Standard growth | 15-25% | healthy software between first funding and growth round |
| Aggressive | up to 40% | recently funded with a mandate to deploy |

Worked example: 1M ARR at 5% = 50K budget; blended CAC 100 gives 500 customers; at 50 per month each, 300K added ARR; 15% annual churn leaves 255K net; goal 1.255M. At 40%: 400K, 4,000 customers, 2.4M added, 3.4M goal. Do not run a 5% allocation while telling the board to expect tripled revenue: the signals are incompatible.

Method 2, goal-based (direction: revenue goal to budget). Best for new companies without CAC history, companies defending a capital ask, or revenue-based financing.

```
budget = [(new ARR / (ARPC x 12)) x CAC] / annual retention rate
```

Example: 1M to 2M ARR, ARPC 50 per month, CAC 100, 15% churn. ARR per new customer 600; need 1,667 customers; raw cost 166,700; divide by 0.85 gives about 196K; round to 200K. Always add a 10-20% experimental buffer (CAC is the main dependency; overestimating it is far cheaper than underestimating). The buffer also funds the next channel before the current one plateaus.

Venture benchmark (3-3-2-2-2) once past 1M ARR with institutional capital: 3x in year 1 and 2 (3M, 9M), then 2x per year (18M, 36M, 72M, ...). Use it only for companies on that path; either show how the plan matches it or defend a slower trajectory explicitly. For bootstrapped companies use linear or step targets.

Blended CAC includes loaded marketing salaries, ad spend, marketing tooling, content production, agency and contractor retainers, outbound salaries, CRM and analytics, divided by new customers in the period. With no history, baseline CAC as one year of revenue from the smallest paid plan, deploy, measure, replace.

Forecast reality check: below public-company scale all forecasts are educated guesses. The budget and annual goal are honest direction-of-travel; the 90-day roadmap is what is actionable; month-by-month projections are illustrative; quarterly review is when the plan adjusts.

Which method: use Method 1 with CAC history and a known posture; Method 2 when a specific goal exists and the question is whether it is funded.

## Growth shape (section 3 and 10)

Phases (real growth is S-curves with plateaus, not a hockey stick):

- 0 to 10K ARR, the grueling phase: typically 6-12 months, many pivots; the binding constraint is finding any channel that works and having runway to keep experimenting.
- 10K to 100K, the treacherous middle: average company reaches about 40K in year one; the threshold to watch is 8-10K MRR, when a founder can typically go full-time; companies fail here by running out of runway as things start to work.
- 100K to 1M, acceleration: about two years total; once past 100K, doubling to 200K often takes a third of the time the first 100K took (critical mass, word of mouth, early customers selling).

Two real patterns: linear (a repeatable machine adding a predictable amount per month; plannable, sustainable) and step-function (plateaus then jumps from a new segment, a major product expansion, or a new channel that compounds; each step needs deliberate investment). Zoomed out they look exponential; do not plan for the myth of doubling monthly.

Layer three S-curves: channel (search 6-12 months to mature; paid quick with diminishing returns; content slow then compounding; partnerships episodic; outbound capacity-limited; PR spiky), product (new use cases, adjacent needs, new segments such as single-user to team), and market (SMB to mid-market to enterprise, one vertical to adjacent, domestic to international; time the move while the current segment still grows). Start the next curve before the current one plateaus.

70/20/10 allocation: 70% current (protect and optimize what works), 20% next (the curve that becomes the 70% in 2-4 quarters), 10% experimental (most fail; winners graduate). Phase-1 companies run closer to 40/30/30; phase-3 with a proven engine 80/15/5. The 10% maps onto the 10-20% experimental budget buffer.

Plateau alerts (two or more on one curve means accelerate the 20% bucket, not push harder on the current): week-over-week additions flat despite equal or more effort; rising CAC on a formerly cheap channel; softening engagement or activation at the top of the funnel; effort up, output flat.

Operational guidance: do not promise exponential; name the binding constraint of the phase; plateaus are not failures; do not confuse growth with growth rate (a company adding 20K MRR each month for two years built a remarkable machine even though the percentage declines).

## Measurement (section 13)

North star: one metric that captures the business-model thesis, derivable from funnel plus revenue, slow enough to be a compass, trading off correctly against other metrics. Not "ARR" alone (an outcome, and gross adds can hide churn). Patterns are in `references/plan-mode.md` (business-model variations).

Leading indicators by stage (examples): Acquisition organic visits per month and per content pillar, store visit-to-install, founder-channel growth to subscribers, event-to-signup; Activation signup completion, time to first key action, trial to paid; Retention week-1/4/12 cohort retention, churn by cohort, lifecycle flow conversion; Referral share rate, active referrers, referral conversion, attributed signups; Revenue ARPU, plan mix, annual-plan share, expansion revenue.

Cadence: weekly review of leading indicators per active S-curve; monthly roll-up and 70/20/10 bucket review (graduate or cut); quarterly plan recalibration (resequence section 10, reallocate budget). Name plateau thresholds per curve so "watch for plateaus" is an operational alert.

## Team and agency model (section 11 RACI)

Strategy lives in-house; execution can be outsourced. Failure modes: hiring a junior tactician first (scattered tactics, no strategy) and buying an agency for strategy (cash burned while the team cannot execute what it does not understand).

- Stays in-house: strategic direction, customer and market understanding, positioning, core product and service delivery, long-term institutional knowledge.
- Safe to outsource: best-in-class specialist implementation (paid operators, technical search, video, design), burst capacity (launch sprints), well-defined strategies with clear scope and success metrics, fresh eyes on old problems. Vague briefs ("help with marketing") produce vague results; write specific deliverables and benchmarks.
- Three functions exist at any size even if one person owns several: growth marketing (demand engine: campaigns, funnel, channels, stack), product marketing (story engine: positioning, messaging, launches, enablement), content marketing (trust engine).
- First hire is a strategist, not a tactician, ideally strong in two disciplines (for example product marketing plus growth). Title conservatively (manager or lead, not head or chief); inflated titles corner the organization as it scales.
- Before the growth stage rely on individual contractors for nearly all outsourced work; deepen agency relationships as the company scales.
- If a function has no strategic owner, the first 90-day move is the hire; if execution capacity is the gap, name the contractor or niche agency in the RACI cell.
