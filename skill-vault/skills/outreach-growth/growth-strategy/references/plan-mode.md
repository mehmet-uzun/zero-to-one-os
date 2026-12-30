# Plan mode: resumable AARRR marketing plan

The deliverable is one markdown document (about 8,000-12,000 words for a company with history; shorter is fine for an early-stage company with limited surface area). It must be specific, exhaustive about tactical surface area, and honest about what the team can execute. Dense, not padded: if a section has nothing to say, write that explicitly.

## File layout (relative to the working project)

Path safety: `<client-slug>` is the client name slugified to lowercase `[a-z0-9-]`. Reject `..`, `/` and absolute paths, and never read or write outside `marketing-plans/`.

```
marketing-plans/<client-slug>/
  materials/        client-provided files (decks, audits, voice doc, analytics exports)
  research.md       written in INIT
  progress.md       state machine
  sections/01.md ... 13.md   approved sections (zero-padded, canonical artifacts)
  final_plan.md     compiled output
```

## progress.md schema

```markdown
# <Client> plan progress

phase: init | review | finalize | finalized
current_section: <number, meaningful in review>
plan_version: v1
last_updated: YYYY-MM-DD HH:MM

## Sections completed
- [ ] 2 Strategic frame   - [ ] 3 Current state   - [ ] 4 Acquisition
- [ ] 5 Activation   - [ ] 6 Retention   - [ ] 7 Referral   - [ ] 8 Revenue
- [ ] 9 90-day roadmap   - [ ] 10 12-month outlook   - [ ] 11 Operations stack
- [ ] 12 Idea bank   - [ ] 13 Measurement, RACI, open decisions
- [ ] 1 Executive summary (synthesized last)

## Approved artifacts
sections/02.md, sections/03.md, ...

## Notes
open decisions, blockers, out-of-band context
```

## Resumption decision tree (check in this order on every invocation)

1. No client folder: fresh plan. Create folder, `materials/`, empty `sections/`. Start INIT.
2. Folder exists, no `research.md`: INIT was interrupted. Resume INIT.
3. `research.md` exists, no `progress.md`: create `progress.md`, start REVIEW at section 2.
4. `phase: review`: resume at `current_section` (or the first unchecked box).
5. `phase: finalize`: re-run FINALIZE.
6. `phase: finalized`: do not silently overwrite. Ask: revise as v(N+1), start a fresh plan in a new folder, or reopen a specific section?

Update `phase` and `last_updated` on every state change. "Start over": ask whether to delete the folder or move it to an `archive/` folder first. "Redo section X": uncheck the box, delete `sections/0X.md`, redraft.

## Phase 1: INIT

1. Read everything in `materials/` (decks, positioning, customer research, store or analytics snapshots, e-mail inventory, prior audits, search research, call notes). Capture key facts into `research.md` as you read.
2. Pull live data where connectors exist (search console or SEO suite, web analytics, billing for MRR, churn, plan mix and LTV by cohort, lifecycle e-mail stats, store funnel). Do not ask the user to paste data that can be pulled.
3. Structured intake for each gap (ten topics):
   1. Overview: one-sentence description in the founder's words, products and tiers, live or beta, GA timeline.
   2. ICP: who it is for, what they say they want vs actually want, stated vs real problem, firmographics.
   3. Funnel today: signups, activations, paid, retention; where is the biggest leak.
   4. Funding: round, raised, burn, runway, active raise and timing.
   5. Team: who owns what, marketing surface area per person, gaps, agencies and contractors, whether the strategic owner is two-skill deep, one-skill deep or tactical-only.
   6. Budget: monthly spend by line (paid, tools, retainers, headcount); what unlocks when the next round closes; blended CAC (full cost); ARPC; annual retention.
   7. Channels active: per AARRR stage, status (live, paused, never tried).
   8. Already done: launches, press, content pillars, partnerships, awards, notable users. Acknowledge them in the plan.
   9. In flight and stuck: drafted but unshipped, blockers, anything actively harmful.
   10. Strategic posture: what to fix this quarter, what to ignore, what the board asks about, constraints (legal, brand, partner).
4. Score the current state with `references/current-state-rubric.md` (17 sections, 0-5 each, total out of 85). Mark "scored from materials" when no prior audit exists; if one exists, ingest its scores and note its date.
5. Write `research.md`: company snapshot, ICP, funnel, funding, team, budget, channels by stage, already done, in flight and stuck, strategic posture, rubric scores, materials read.

Never pretend data exists. Unknowns become `[TBD: to confirm with team]` and open decisions.

## Phase 2: REVIEW

Initialize `progress.md` (`phase: review`, `current_section: 2`). Walk sections in order 2, 3, ..., 13, then synthesize section 1 last (it depends on all others) but present it first in the final document. For each section: present the draft (long sections as an outline first), ask "approve, adjust or expand?", iterate, save to `sections/NN.md`, tick the box, move on.

If the client has documented voice rules, every section must respect them; redraft before showing a violating draft.

## The 13 sections

Title block: `# <Client> Marketing Plan v1`, prepared by, for, date, status (draft for team review).

| # | Section | Purpose and contents |
|---|---|---|
| 1 | Executive summary | 400-700 words, lift-and-share. One-sentence frame of what the plan optimizes for; three big bets ranked by leverage (a paragraph each); what twelve months plausibly looks like; the six or so 90-day priorities. Names and numbers, no abstractions. |
| 2 | Strategic frame | 800-1500 words. What the company is in one sentence; the category claim; ICP distilled (4-6 bullets, stated vs real problem); business-model logic and the compounding channel thesis; brand voice non-negotiables (vocabulary yes/no lists, CTA rules, tone); the market-quality quadrant. Lift from existing positioning; flag contradictions as open decisions. |
| 3 | Current state | 1000-2000 words. Team table (person, role, marketing surface area); current budget by line, blended CAC, spend as % of ARR, funding tier; growth phase and S-curve positions; already-done table (asset, status, leverage); in-flight table (item, status, blocker); stuck table (issue, cost of inaction, action); the 17-row rubric snapshot with total and a 2-4 sentence shape interpretation. Honest over polished. |
| 4 | Acquisition | How strangers become aware. Current state; numbered moves (search content, store or marketplace optimization, founder-led channels, PR amplification, events, commerce surface, B2B sales support, paid layer held until its tier unlocks); 90-day moves by week; 12-month by quarter; skills and tools. Name channels current, planned and skipped with reasons. |
| 5 | Activation | Once someone tries the product, does the experience convert? Bedrock fixes (broken signup, gates), onboarding rebuild or tests (usually the highest-leverage move), listing rewrite crossover, lifecycle flow ship order, paywall review. Same sub-structure as 4. |
| 6 | Retention | Do converted users stay and deepen? Lifecycle flows (post-purchase, lapsed, win-back), preference centers, churn reconciliation (metric definitions often disagree across surfaces), annual-plan default tests, support as marketing. Ship lifecycle flows in order of content stability: flows that do not reference changing screens first, onboarding e-mails last; win-back is a quarterly campaign, not a one-time flow. |
| 7 | Referral | Do retained users bring more users? Lead with whoever already raised a hand (inbound ambassadors) instead of waiting for a complete program; share-after-value moments; founder as referrer zero; gifting. Detail in `references/referral-affiliate.md`. |
| 8 | Revenue | What is charged, who pays, how it compounds. Run a pricing audit first (listed vs effective price; discounts, trials and plan mix distort the read). Required unit-economics table: ARPC, blended CAC, annual retention, LTV (rough: ARPC x 12 / annual churn), LTV/CAC (healthy above 3). Long-term value pools are flagged, not executed. |
| 9 | 90-day roadmap | Tables with an owner on every row. Weeks 1-2 Unblock (highest confidence, lowest cost, remove what is broken); weeks 3-4 Foundation; weeks 5-8 Velocity; weeks 9-12 Compound plus review prep. Columns: move, AARRR stage, owner. |
| 10 | 12-month outlook | Framing: budget method and arithmetic, annual total plus experimental buffer, honest end-of-year goal, growth pattern (linear, step-function, layered S-curves). Per quarter: funding state and tier, one-sentence focus, 5-8 outcomes, 3-5 numeric KPI targets, which S-curves are growing, plateauing, or being staged. |
| 11 | Operations stack | The thesis (a small team plus skills and read connectors can do the work of a larger org); skills mapped to AARRR stages plus cross-cutting; data connections per stage and which are future or not yet wired; one concrete example proving it works; capability unlocks by funding tier (headcount, tooling, channels); RACI by function (growth, product marketing, content): strategy owner in-house, execution by contractors or small niche agencies. |
| 12 | Idea bank | Cross-reference of the idea library against AARRR stage with a status per idea: Now (Q1), Q2, Q3+, Q4+, Skip or off-brand (with rationale). End with counts per stage, count skipped and why, share of available tactical surface covered. See `references/idea-bank.md`. |
| 13 | Measurement, RACI, open decisions, appendix | North-star metric specific to this business model (not generic ARR); leading indicators per AARRR stage; review cadence (weekly, monthly, quarterly recalibration); weekly indicators per S-curve with plateau thresholds; RACI table; open decisions ranked by impact (what each blocks); appendix links to files the team can actually access. |

Closing line: `<Client> Marketing Plan v1. Prepared by <author>, <date>. For team review and discussion.`

Section-done heuristics: 1 is understandable without the rest; 2 has voice rules explicit enough for a new copywriter; 3 gives every in-flight item an owner and a blocker; 4-8 each move names a skill and a tool; 9 every row has an owner; 10 names the funding tier per quarter; 11 contains one concrete example; 12 has reasons for skips; 13 has a company-specific north star.

## AARRR primer and the binding constraint

| Stage | Question | Example metrics |
|---|---|---|
| Acquisition | How do strangers become aware? | visits, qualified leads, signup-page sessions, store visits, CAC by channel |
| Activation | Do they reach a first valued experience? | signup completion, time to value, first key action, trial to paid |
| Retention | Do they stay and deepen? | week-1/4/12 retention, churn, DAU/WAU/MAU |
| Referral | Do retained users bring others? | viral coefficient, share rate, attributed referrals |
| Revenue | What do they pay, how does it compound? | ARPU, LTV, expansion revenue, ARR |

Signup boundary rule: signup intent (landing on the signup page) is Acquisition; signup completion and everything after is Activation. Brand and content are cross-cutting (strategic frame and operations stack), never a sixth stage.

Assign each move to the stage where its primary measurable impact lands; mention crossover. When in doubt, ask where removing the move would hurt most.

Diagnose the binding constraint, then sequence moves there first:

- No users yet: Acquisition (first 100 users).
- Users bounce (low signup completion, store conversion, onboarding completion; day-1 to paid far below day-30 to paid): Activation.
- Activation works but users churn (month-1 retention below category norm, activated users lapse in 7-14 days): Retention.
- Retention strong but growth slow (loved but not shared, unstructured inbound referrals, untested pricing, low ARPU): Referral and Revenue, which often cluster.
- Everything works at small scale: Acquisition (scaling).

Present stages in funnel order regardless of priority; signal priority in the executive summary and by giving the most leveraged section the most depth. An evenly distributed plan usually means the diagnosis was weak; revisit the funnel intake.

Stage sequencing principles: Acquisition builds the organic compound first and layers paid later. Activation gets to first felt value fast and cuts friction between "opens the product" and "has the converting experience". Retention ships lifecycle flows in content-stability order. Referral leads with those already raising a hand. Revenue audits pricing before testing changes.

## Business-model variations

| Model | Acquisition leans on | Activation | Retention | Referral | Revenue |
|---|---|---|---|---|---|
| B2B software | search content, outbound, professional network | signup plus trial | engagement plus account management | customer advocacy | expansion and net retention |
| Consumer app | store optimization, paid social, creators, PR | onboarding, first session, paywall | lifecycle e-mail and push | sharing mechanics | subscription plus upsell |
| Hardware-led | PR, retail, marketplace, store SEO | unboxing, setup, first use | companion software, community | gifting, reviews | blended hardware, accessory, subscription LTV |
| Marketplace | supply first, then demand | two funnels (supply and demand) | repeat transaction frequency | both sides | take rate x GMV |
| Developer tool | technical content, developer relations, docs SEO | first build or integration | depth of integration | team adoption | seats and usage |

North-star patterns: B2B subscription net revenue retention; consumer subscription blended LTV/CAC; marketplace liquidity x take rate; developer tool weekly active developers x paid conversion; content business readers x revenue per session; commerce repeat rate x order value x frequency.

## Phase 3: FINALIZE

1. Set `phase: finalize`. Concatenate `sections/01.md` to `13.md` in canonical order into `final_plan.md`, with a title block, version marker and anchors that paste cleanly into a document tool.
2. Verification pass:
   - Idea numbers match the idea bank; related-skill mentions exist or are flagged as external.
   - Every tool in section 11 exists in the intake stack or is flagged "future, not wired".
   - No machine-specific absolute home-directory paths.
   - Voice check against documented rules.
   - Every `[TBD]` or unanswered intake question appears in section 13's open decisions, not hidden in the body.
   - Every "already done" item from `research.md` is acknowledged somewhere.
3. Print a summary (path, approximate word count). Offer publishing to a shared repository only on explicit request; use repo-relative paths in the appendix, and never push without approval.
4. Set `phase: finalized`, stamp `last_updated`.

## Failure modes

Skipping intake (generic plan); pretending data exists; ignoring brand voice; padding the idea bank; glossing over uncomfortable metrics; forgetting funding-stage logic (turns a plan into a wish list); reporting a month-by-month forecast as if it were precise.
