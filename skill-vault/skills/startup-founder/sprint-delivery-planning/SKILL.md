---
name: sprint-delivery-planning
description: "Compute sprint capacity and commitment, forecast delivery with percentile ranges, track sprint health, retro, kanban WIP, status. TR: sprint planlama, kapasite, velocity, teslim tahmini, ne zaman biter, retrospektif, kanban"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Sprint and delivery planning

Plan and track delivery with explicit arithmetic, ranges instead of dates, and evidence before "done". Modes: sprint (capacity and commitment), forecast, health and retro, kanban, status report.

## When to use
- Sprint planning: capacity math, carry-over, commitment vs flexible scope.
- "When will it be done": delivery forecast from history.
- Sprint health score, retrospective follow-through, velocity trend.
- Kanban board: WIP limits, triage, stale or blocked work.
- Layered status report for a team, stakeholders or executives.

## When not to use
- Writing stories and acceptance criteria: use `user-stories-backlog`.
- Deciding what to build or ranking features: use a product strategy or prioritization skill.
- Fewer than 3 sprints of history and no throughput data: give a hand-made range and label it an estimate.

## Requirements
- `python3` (standard library only). The analysis scripts are optional; every mode also works by hand.
- Sprint history as JSON in the shape of `assets/sample_sprint_data.json` (schema in `references/sprint-data-schema.md`). Export from the tracker and map fields; never invent numbers.
- Tracker access (MCP, CLI or manual paste) is optional. Without it, read a local markdown board.

## Steps
1. Pick the mode from the request: sprint planning (Mode 1), "when will it be done" (Mode 2), health or retro (Mode 3), kanban board (Mode 4), status report (Mode 5).
2. Collect inputs first: sprint history JSON (see `references/sprint-data-schema.md`), team calendar, current board. Missing numbers are asked for or written as `unknown`, never invented.
3. Run the mode below, showing arithmetic line by line; use the scripts when the history file exists.
4. Apply the governance rules, then the checks under Verification before reporting.

## Mode 1: Sprint capacity and commitment

1. Raw capacity = team size x working days x focus factor (default 0.7; ask if unknown).
2. Subtract line by line: leave and holidays, on-call or support rotation, ceremonies (about 10%), known interrupts. Show every line.
3. Cross-check against the mean of the last 3 sprints' completed points (not committed). If computed capacity exceeds it by more than 15%, plan to the trailing mean and say so.
4. Reconcile three numbers and take the smallest: computed capacity, trailing 3-sprint mean, Monte Carlo p70 per-sprint value from `velocity_analyzer.py` (`forecasted_per_sprint`, the total reached in at least 70% of runs divided by sprints ahead).
5. Carry-over first: re-estimate each unfinished item by remaining effort (never the original estimate) and subtract it before adding new scope. If carry-over exceeds about 30% of capacity, report a systemic over-commitment signal and plan smaller, not a bigger push.
6. Definition-of-ready gate per story; failing items go to "needs refinement", not the sprint: clear actor, action, outcome; testable acceptance criteria; estimated by the team; dependencies resolved or scheduled; small enough for one sprint.
7. Commit 80-85% of the planning number; hold 10-15% as separate flexible (stretch) scope. Commitment and flexible scope are listed apart.
8. Output: sprint goal (one sentence; every committed item serves it), capacity table (raw, deductions, net, trailing mean, planning number), carry-over, committed scope, flexible scope, risks and dependencies with human owners, DoR exceptions (empty if the gate held).

Availability factors when only a rough number exists: full sprint 1.0; one member out half the sprint 0.9; holiday in sprint 0.8; several members out 0.7.

## Mode 2: Delivery forecast

- Sprint-based: `python3 scripts/velocity_analyzer.py sprint_data.json --format json` gives trend, coefficient of variation (CV) and a Monte Carlo forecast at 50/70/85/95% (N% = reached in at least N% of runs, so higher confidence gives a lower number; the seed is fixed).
- Item-based ("when will these N items be done"): `python3 scripts/throughput_forecast.py --history 4,6,3,5,7,5 --remaining 24`.
- Refuse when history is thin: fewer than 3 sprints for velocity analysis, fewer than 10 completed items for a throughput forecast.
- The p70 value is the commitment ceiling. Quote percentile ranges; never one date. If CV is above 20%, say the forecast is volatile.
- Velocity is a diagnostic signal, not a target; do not push a team to raise it.
- Three-point estimates for non-sprint work: expected = (optimistic + 4 x likely + pessimistic) / 6; put buffer proportional to uncertainty on the longest dependency chain and check the critical path against the real dependency chain.

## Mode 3: Sprint health and retrospective

1. `python3 scripts/sprint_health_scorer.py sprint_data.json --format text` scores six weighted dimensions out of 100: commitment reliability 25%, scope stability 20%, blocker resolution 15%, ceremony engagement 15%, story completion distribution 15%, velocity predictability 10%.
2. `python3 scripts/retrospective_analyzer.py sprint_data.json --format text` gives action-item completion, recurring themes and maturity stage.
3. Open the retro with the health score and the lowest dimensions. If action completion is below 60%, allow at most 3 new actions. Every action needs a named owner and a measurable success criterion.
4. A metric that was not measured is reported as `unknown`; never fill in velocity, satisfaction or resolution time from guesses.
5. Targets: health above 80, commitment reliability above 85%, scope change below 15%, blocker resolution under 3 days, velocity CV below 20%, retro action completion above 70%.
6. Derive health from signals (aging work, scope churn, schedule variance) and report the gap against any self-declared red/amber/green status.

## Mode 4: Kanban

- Columns: Backlog, Ready, In Progress, Review/Blocked, Done/Archived. Default WIP limit for In Progress is 3; flag Review/Blocked above 5.
- When WIP is at the limit, do not pull new work; finish or unblock first.
- Triage with urgency x importance: urgent and important do now; important only schedule; urgent only delegate; neither archive.
- Board health alerts: items not updated for 30+ days (stale), high-priority items without an owner, items In Progress more than 7 days, overdue items. Put summary counters at the top of the report.
- For a markdown or manual board, ask for the pasted board state and offer to write it back to a local file.

## Mode 5: Status report

- Layers: team gets sprint-level detail; stakeholders get a milestone summary; executives get exceptions only.
- Start with the headline (what shipped or what is at risk). Name each blocker and who it waits on. End with exactly one explicit open question that would unblock progress. Keep the summary under 200 words.
- Include scope completion, timeline assessment (on track, at risk, delayed) and top 3 risks with trigger conditions. Escalate a blocker within 4 hours with a proposed resolution path.
- Ask before declaring done: "Which single observable outcome proves DONE, and which command shows it?"

## Governance rules
1. Every task has a named human owner; agent-produced work also has a named human reviewer.
2. Acceptance must be machine-checkable: a command or a threshold. "Looks good" is not acceptance.
3. No "done" without evidence; an exhausted budget or attempt cap is an escalation, not a success.
4. Destructive or irreversible tracker actions (delete, permission change, bulk transition) need explicit human approval and a rollback note. Do not invent tool names that the connected tracker does not expose.
5. Changing the team's framework or reassigning people is a human decision: recommend and stop.
6. Multi-project portfolio mode (optional): stop and resolve data first if any project's composite health is below 60, escalate to the sponsor if a risk score exceeds 18, and flag reallocation if team utilization is above 90% or below 60% (target band 70-85%).

## Verification
- Capacity table adds up line by line; planning number is the smallest of the reconciled values.
- Committed points do not exceed 85% of capacity; carry-over was subtracted first.
- Forecast output is a percentile range and was refused when history was thin.
- Scripts run: `python3 scripts/velocity_analyzer.py assets/sample_sprint_data.json` reports 6 sprints and average velocity 20.2; the health scorer reports 78.3/100; the retro analyzer reports 46.7% action completion.

## Pitfalls
- Planning to hoped-for capacity instead of demonstrated throughput.
- Carrying the original estimate for unfinished work.
- Reporting one finish date; always report a range.
- Counting carried-over or partial work as velocity.
- Treating velocity or the health score as a goal: it invites gaming.
- Inventing unmeasured metrics instead of writing `unknown`.

## References
- [references/sprint-data-schema.md](references/sprint-data-schema.md)
- [references/forecasting-and-retro.md](references/forecasting-and-retro.md)
