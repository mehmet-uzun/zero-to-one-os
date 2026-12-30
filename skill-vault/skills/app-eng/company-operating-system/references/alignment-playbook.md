# Alignment audit playbook

Strategy usually fails in the cascade, not in the boardroom: the further a goal is from the strategy that produced it, the less it reflects the original intent.

## Step 1: strategy articulation test

Ask five people from five different teams: "What is the company's most important strategic priority right now?"

| Result | Reading |
|---|---|
| All five agree | Articulation is clear |
| Three or four give similar answers | Loose; clarify and repeat |
| Fewer than three agree | Strategy is not clear enough to cascade; fix this before the cascade |

Format test: the strategy fits in one sentence. "Win the mid-size segment in one region before the next funding round" passes; a paragraph of equal-weight priorities fails. Also ask the newest team member.

Compress to a one-page filter before cascading: where we are going (a short vision), top 3 priorities each with one owner, what we are NOT doing (as important as the priorities, otherwise every team adds its own), and how success is measured.

## Step 2: cascade map

```
Company goals -> department goals -> team goals -> individual priorities
```

For every goal ask: which company goal does it support; if it is 100% achieved how far does it move that goal; is the link direct or theoretical.

## Step 3: detect the three failure patterns

Run `python3 scripts/alignment_checker.py --file okrs.json` (format: `--sample`), then review by hand.

- Orphan goals: no parent company goal. Symptom: "we worked on this a quarter and nobody above seems to care." Fix: connect or cut. Every goal needs a parent.
- Conflicting goals: two goals that both succeed and produce a worse outcome (volume-driven closing vs satisfaction scores). Fix: cross-functional review before the period starts and a shared guardrail metric (for example new-customer 90-day churn) owned by both teams.
- Coverage gaps: a company goal supported by zero teams. Nobody owns it, so it will not happen. Fix: explicit single owner. Four or more supporting teams on one goal is a signal to check the others are not neglected.

## Step 4: silos

Signals: a department hits its goals while the company misses; teams do not know what adjacent teams do; "that is not our problem"; escalations only flow up; data is not shared between dependent teams.

Root causes: incentive misalignment, no shared goals, no shared language, geography or time zones.

Measure: how often teams request things from each other versus proceed alone; time to resolve a cross-functional issue; can a member describe the adjacent team's current priorities.

## Step 5: communication gaps

Message decay: leadership says it, managers filter it, teams hear a modified version. Sources: ambiguity (too high level), frequency (one all-hands is not enough repetition), medium mismatch, trust deficit ("we have heard this before").

Countermeasures: repeat across formats (written, spoken, visual, story), create a shared name for the strategy, test comprehension (ask people, do not rely on what was sent), use a recent real decision as the example, and ask "what changed about how you work since the last strategy update?"

## Step 6: realignment protocol

1. Do not open with what is wrong; open with where the company is heading and the wish to stay connected.
2. Re-cascade in a workshop, not a memo: company goal owners present the why (60 min), department leads draft their response (90 min), cross-check for conflicts and gaps (60 min), resolve and assign coverage before publishing (30 min), then each lead repeats with their team within a week.
3. Fix incentives before goals: if department heads are rewarded for local metrics that conflict with company goals, goal-setting alone will not fix it.
4. Reserve 20-30% of team goals for team-defined goals that still connect to company direction.
5. Cascade the why, not only the what ("to prove fit before the next raise" changes behavior).
6. Install the check below.

## Cadence of alignment checks

- Two weeks before a period starts: teams review current goals; run the checker.
- One week before: cascade workshop, conflict review, coverage assignment.
- Week 1: every team goal has a documented parent; shared goals have co-owners; guardrails are in place.
- Monthly: add to each department review "how is our work moving the company goals; what is the connection". If the lead struggles, the cascade broke.
- Weekly: add to the leadership meeting "is anything in your team at odds with the strategy".

## Alignment score (0-10 each, total /50)

| Area | Question |
|---|---|
| Strategy clarity | Can five people from different teams state the strategy consistently? |
| Cascade completeness | Do all team goals connect to company goals? |
| Conflict detection | Were cross-team conflicts reviewed and resolved? |
| Coverage | Does every company goal have explicit team ownership? |
| Communication | Do behaviors reflect the strategy, not just stated understanding? |

45-50 maintain; 35-44 fix the weak areas; 20-34 misalignment is costing results; below 20 treat as strategic drift.

## Patterns by company size

| Size | Pattern | Fix |
|---|---|---|
| Under 20 | Alignment is informal through daily contact | Start documenting strategy at 10-12 people, before it hurts |
| 20-60 | Functions form; engineering builds what sales did not ask for, sales promises what engineering did not plan | Shared quarterly planning, monthly pipeline update to engineering |
| 60-200 | More layers, managers filter differently, cross-functional work stalls at the intersection | Cross-functional goals, shared metrics, alignment check in planning |
| 200+ | Business units drift into their own goals and may compete for the same customer | Annual alignment session, one visible goal system, a named alignment owner |

## Red flags

Teams hit goals while the company misses; cross-functional projects take 3x longer than planned; strategy updates but team priorities do not change; new initiatives announced without a link to existing goals; department heads optimize headcount or budget over company outcomes.

## Shared-ownership goal format

```
Objective: <what we achieve together>
Primary owner: <team A>   Contributing owner: <team B>
KR owned by A: <metric>
KR owned by B: <metric>
Shared KR (needs both): <metric>
```
