---
name: growth-strategy
description: "Build a growth or marketing plan beyond paid ads: AARRR plan, 90-day to 12-month roadmap, channel selection, idea backlog, launch campaign with max CAC, referral or affiliate, free tool, co-marketing, webinar funnel. Büyüme planı, lansman kampanyası, kanal seçimi. Ücretli medya için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Growth Strategy

Decide which growth moves to make, in which order, at which economic threshold, and keep the decision resumable. Covers the non-paid side of growth: a full AARRR plan, channel choice, an idea backlog, launches, referral and affiliate programs, free tools, partnerships, webinars and events, and an adversarial review board for contested decisions.

Paths below (`references/...`, `scripts/...`) are relative to the directory that contains this SKILL.md.

## When to use

- A written marketing or growth plan: 90-day roadmap, 12-month outlook, go-to-market plan, AARRR plan, fractional-CMO style engagement.
- "Where should we spend our limited time or money?" (channel selection, idea shortlist for a stage and budget).
- Planning a launch or a feature announcement.
- Designing or fixing a referral, affiliate or ambassador program.
- Deciding whether to build a free tool (engineering as marketing).
- Choosing partners or planning a joint campaign.
- Planning or rescuing a webinar, hosting an event, sponsoring, speaking.
- A contested strategic call that needs several opposing lenses.

## When not to use

- Paid media (campaign structure, bids, creative testing): use the paid-media skills in this library.
- Pricing and offer design, copywriting, e-mail sequences, SEO audits: hand off to the matching skill once direction is set (see "Hand-offs").
- A single-channel tactical document: use that channel's skill.
- Positioning from scratch: run a positioning exercise first; this skill consumes its output.

## Pick the mode

| The request is about | Mode | Load |
|---|---|---|
| A complete plan, roadmap, GTM | Plan | `references/plan-mode.md`, `references/current-state-rubric.md`, `references/stage-budget-growth.md` (market size question: `references/market-sizing.md`) |
| What to do, which channel, ideas for my stage | Ideas and channels | `references/idea-bank.md` |
| Launch, announcement, early access | Launch | `references/launch.md` (new site or migration: also `references/site-launch-qa.md`) |
| Launch campaign from panel, competitor and unit-economics evidence; max CAC; launch-directory prep | Launch, evidence-led | `references/launch.md` "Evidence-led launch campaign" and "Launch-directory strategy", `scripts/max_cac.py` |
| Referral, affiliate, ambassador, viral loop | Referral | `references/referral-affiliate.md`, `scripts/referral_roi_calculator.py` |
| Free calculator, grader, generator | Free tool | `references/free-tools.md`, `scripts/tool_roi_estimator.py` |
| Partners, integrations, joint campaign | Partnership | `references/partnerships.md` |
| Webinar, event, sponsorship, talk | Webinar and events | `references/webinar-events.md`, `scripts/webinar_funnel_scorer.py` |
| Contested decision, "argue both sides" | Council | `references/council.md` |

Load only the files the mode needs. Mixed requests combine modes (a plan usually pulls in the idea bank and one or two program playbooks).

## Before any mode: context check

Context path: when the zero-to-one-os profile sets `brands[].context` for the brand (`python3 <this directory>/../../../scripts/profile.py --get brands`), read that canonical product context file first; it wins over project copies.

1. Read any existing positioning, audience or brand-voice file in the project (for example `.agents/product-context.md` or a `docs/` positioning note) before asking questions; ask only for what is missing.
2. Establish four facts, or mark them `[TBD]` and surface them as open decisions (never guess them):
   - Stage and funding state (pre-revenue, bootstrapped, seed, later) and the monthly marketing budget.
   - Team: who touches marketing, hours per week available.
   - Unit economics: average revenue per customer, annual retention, blended CAC (all marketing cost, not ad spend alone), LTV.
   - The one thing the owner wants fixed this quarter and the one thing to ignore.
3. Run the market-quality gate before planning how to market (see below).

### Market-quality gate: problem size x frequency

Score the core problem the product solves on size (how painful when it occurs) and frequency (how often felt).

| | Low frequency | High frequency |
|---|---|---|
| Large problem | Winnable but costly to keep top of mind; long cycles, retargeting-heavy | Best quadrant; marketing compounds |
| Small problem | Weakest; hard to justify attention or spend | Habit-forming but easy to churn on price; retention carries it |

Name the quadrant in the plan. A weak quadrant constrains realistic CAC, channel mix and budget; say so plainly and list it under open decisions instead of papering over it.

If the gate raises "is this market big enough?", size it with `references/market-sizing.md`: TAM, SAM and SOM, four triangulation methods (bottom-up, search-led, competitor-led, channel-led), a 10-factor attractiveness scorecard, and a confidence-labeled range instead of one precise number.

## Operating principles

- Marketing is a portfolio, not a campaign calendar. Prefer assets that compound (search content, a list, a community, a referral loop) over one-off spikes. No single move is the answer; plans win by stacking many small compounding assets and diversifying.
- One asset, many returns: favor assets with downstream reuse (a cornerstone piece feeds search, e-mail, social and a talk).
- Earn attention rather than buying a captive audience; outcomes are non-deterministic, so run bets with kill criteria.
- Every move names its mechanism and its leading indicator. "Post more and hope" is not a line item. If it cannot be tied to a measurable, call it an experiment with a kill criterion.
- Fix the leak before pouring water in: diagnose the binding AARRR stage first (see `references/plan-mode.md`).
- Build organic compounding assets first; layer paid on a working organic baseline. Premature paid amplifies what is broken.
- Early stage: one primary channel and one secondary channel, a 30-day bounded experiment per channel, then double down or stop. No "give it another month".
- CAC guardrail: acquisition cost below one third of LTV before scaling any paid layer.
- Do not promise exponential growth. Real growth is linear stretches plus deliberate step changes; plateaus are the gap between two S-curves and should already have a successor ramping.
- Every plan is customized to the real budget, team, stage and current channels. A generic plan is a failed plan.

## Channel selection (early stage procedure)

1. List channels where the target users already spend time.
2. Score each 1-5 on reach, cost, time to results, compounding potential.
3. Pick ONE primary and ONE secondary channel. No more.
4. Run a 30-day experiment on the primary: bounded budget (for example a small fixed sum or 20 hours), pre-written hypothesis, success threshold.
5. Measure cost per lead, lead quality, conversion to paid.
6. Double the investment or stop. Record the result in the idea backlog.

Channel S-curve reminders: search content takes 6-12 months to mature and then pays for years; paid delivers quick wins with diminishing returns; partnerships are episodic with high yield when the right partner aligns; outbound is predictable but plateaus at team capacity; PR is spike-driven. Start the next channel before the current one plateaus (70% current, 20% next, 10% experimental by default; 40/30/30 while still hunting for any channel that works).

## Plan mode (summary)

Full procedure in `references/plan-mode.md`. Three resumable phases: INIT (intake, research, score the 17-section current-state rubric), REVIEW (13 sections, approve each, save each), FINALIZE (compile, verify, mark finalized). State lives in `marketing-plans/<client-slug>/progress.md` (path safety below); a finalized plan is never overwritten silently (ask: revise as v+1, start fresh, or reopen one section).

The 13 sections: executive summary, strategic frame, current state, acquisition, activation, retention, referral, revenue, 90-day roadmap, 12-month outlook, operations stack, idea bank, measurement and open decisions. Sections 4-8 each name the AARRR stage, the numbered moves, 90-day and 12-month views, and the skill or tool that executes each move.

Budget method (pick one, show the arithmetic): revenue-based (5-40% of ARR; 5% conservative, 15-25% standard growth, up to 40% when deploying raised capital) or goal-based: `[(new ARR / (ARPC x 12)) x CAC] / annual retention`, plus a 10-20% experimental buffer. Details and the funding-stage ladder in `references/stage-budget-growth.md`.

### Path safety (plan files)
Build `<client-slug>` only by slugifying the client name to lowercase `[a-z0-9-]` (drop every other character). Reject `..`, `/` and absolute paths in the slug or in any file name, and never read or write outside `marketing-plans/`. This keeps one client's plan and data from leaking into another client's context.

## Capability lock by stage

State the current tier in the plan and mark every move that needs a later tier as "held until tier N". Tiers (tooling only; paid acquisition per month): pre-seed or bootstrapped (organic only, no paid), after first funding (small paid test budget, first dedicated marketing hire), after deployment (paid across 2-3 channels, designer), growth round (full team forming, brand campaigns), later (full org). Never pretend paid budget exists before it does. Detail in `references/stage-budget-growth.md`.

## Ideas and channels mode (summary)

Use `references/idea-bank.md`: a numbered idea library by category with a stage x budget x time-horizon x use-case cross index and an output format. Suggest 3-5 ideas, each with: what it is, why it fits this situation, first 2-3 steps, expected outcome, resources needed. Ask first about stage and goal, budget and team, what already worked or failed, and which competitor tactics the owner admires. The idea bank also feeds plan section 12: map ideas to AARRR stage and a status (Now, Q2, Q3+, Q4+, Skip with a reason).

## Launch mode (summary)

Use `references/launch.md`. Run the readiness gate first (simple, lovable, complete; neither stealth mode nor "one more feature"), then structure channels as owned, rented and borrowed, run the five phases (internal, alpha, beta, early access, full), size announcements by update magnitude, and use the campaign gate: no copy before approved positioning and campaign angle; every claim consistent across ad, page and e-mail.

When buyer-panel, competitor, offer and unit-economics files exist (for example `founder/<slug>/`), run the evidence-led campaign in the same file: cheapest real test first, hooks mapped to panel reason codes, `max CAC = contribution x purchases per buyer` from `scripts/max_cac.py` (net of KDV, VAT or sales tax; TRY or USD), a D-14 to D+16 dated calendar, simulation-to-reality calibration, and reviews on day 7, 14 and 30. Launch-directory plans score preparation layers first and follow the honesty rules: no fake scarcity, no coordinated votes, no fake social proof. Simulated results are never customer evidence.

## Program playbooks (summary)

- Referral and affiliate: `references/referral-affiliate.md`. Diagnose viral potential first; engineer product-embedded mechanisms before paying rewards; size rewards from LTV and CAC with the calculator; reward at the aha moment; double-sided rewards when the referral rate is under 1%; affiliate power law and fraud controls.
- Free tools: `references/free-tools.md`. Eight-factor scorecard, break-even rule (lead value x expected leads must exceed build plus maintenance), value before gate, named maintenance owner.
- Partnerships: `references/partnerships.md`. Five partnership types, six-criteria partner score, agreement outline.
- Webinars and events: `references/webinar-events.md`. Funnel math from the goal backwards, show-up system, live-to-close arc, event portfolio selection, sponsorship go/no-go math, speaking.
- Webinar texts (run sheet, opening and transition script, slides, reminder, replay, no-show and partner copy, question prep): `references/webinar-production.md`.

## Council mode (summary)

For decisions where the main risk is a one-sided view. 3-5 lenses, always at least one designated dissenter, a disagreement map naming the underlying trade-off and the evidence that would settle it, and a chair's synthesis. Lenses are generic archetypes, the output is labelled a simulation, and invented quotes are forbidden. Procedure in `references/council.md`.

## Steps (common to every mode)

1. Identify the mode and load only its references.
2. Run the context check; list unknowns as `[TBD]` open decisions.
3. Write the success criterion first: `1. step -> verify: check` (for example "channel shortlist -> verify: each channel has a hypothesis, a metric and a kill date").
4. Produce the deliverable in the mode's format (plan sections, idea cards, launch checklist, program spec, scorecard, council output).
5. Run the quality bar below.
6. Save to the project (plans under `marketing-plans/<client-slug>/`); do not publish or send anything externally without explicit approval.

## Verification

Done only when all hold:

- Every move names its AARRR stage, an owner, a leading indicator and, for experiments, a kill criterion.
- Every number is labelled measured, benchmark or assumed; unknown inputs are open decisions, not guesses. CAC unknown is the highest-impact open decision.
- Moves that need a later budget tier are marked held, not scheduled.
- The skip list in any idea bank has reasons, not just absence.
- Cross-checks pass: idea numbers match `references/idea-bank.md`; no machine-specific paths; every "already done" item from intake is acknowledged in the plan.
- For calculator-backed claims, the script was run with the real inputs and the output quoted (see Requirements).

## Quality bar

Good plans: every recommendation anchored in the client's real budget, team and channels; a 90-day roadmap with owners; funding-stage logic explicit; the executive summary can stand alone and be read in 60 seconds; open decisions explicit and ranked by impact; work the team is proud of acknowledged.

Failure modes: tactics listed without sequencing; moves the team cannot execute at its size; skipped intake; invented metrics; sugar-coating uncomfortable numbers (churn, activation); generic language ("build a community", "improve SEO") without a specific move; padding the idea bank with ideas that clearly do not fit.

## Hand-offs

Once direction is set, execute with the matching skill: positioning, offers and pricing, copywriting, e-mail sequences, search optimization, onboarding, paid media operations, experiment program (run tests with the experiment skill), analytics tracking. This skill decides what and when; those skills produce the asset.

## Requirements

- No external service is required. Everything works from the project files and the conversation.
- Optional: web search for market and competitor facts; read connectors for analytics, billing or search-console data (pull data directly instead of asking the user to paste it).
- Optional paid tooling (affiliate platforms, referral platforms, partner-overlap tools, SEO suites) is named only as a category in the references; a spreadsheet and the bundled scripts are enough to start.
- Scripts need only `python3` (standard library):
  - `python3 scripts/referral_roi_calculator.py [params.json]`
  - `python3 scripts/tool_roi_estimator.py [params.json]`
  - `python3 scripts/webinar_funnel_scorer.py [funnel.json | --sample]`
  - `python3 scripts/max_cac.py --contribution <net> --purchases <n> --currency TRY|USD [--numbers numbers.json] [--channel NAME=CAC] [--json]`
  - `python3 scripts/test_growth_scripts.py` (smoke tests), `python3 scripts/test_max_cac.py` (unittest)

## Pitfalls

- Planning before the market-quality gate: effort goes into a weak-quadrant problem with no warning.
- Counting only ad spend in CAC; a team that "does not run ads" still has a CAC (salaries, content, tools, retainers, founder time).
- Optimizing registrations, badge scans, impressions or followers; track qualified conversations, meetings, pipeline and revenue.
- Treating one bad event, one bad channel test or one bad month as proof a whole channel is dead; judge each instance, and judge programs on a 2-3 instance trend.
- Over-engineering the forecast: the budget and annual goal are honest direction-of-travel numbers, the month-by-month projection is illustrative.
- Hiring a junior tactician first or buying an agency for strategy: strategy stays in-house; execution can be contractors or small niche agencies.
- Council or plan used as a substitute for doing the work: the council decides direction, execution skills produce assets.
