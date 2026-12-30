---
name: company-operating-system
description: "How the company is run: operating cadence, weekly scorecard, OKR cascade and alignment, orphan or conflicting goals, silos, org health check, change management, culture. TR: şirket işletim sistemi, yönetim ritmi, hizalama, OKR kademesi, kültür."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Company Operating System

Make the way a company is run explicit, measurable and fixable: how strategy reaches daily work, how often the leadership looks at what, who owns each outcome, how healthy each function is, how change is rolled out and what culture is rewarded.

## When to use

- Teams pull in different directions, goals do not connect, departments optimize locally.
- Setting up or auditing management rhythm: ownership chart, weekly scorecard, meetings, 90-day priorities.
- A health check across the whole company before a board review.
- Rolling out a reorganization, tool change, pivot or culture change.
- Writing values and a culture code, or building the company context file other strategy work reads.

## When not to use

- Sizing a market or country selection: `market-opportunity-research`.
- Competitor work: `competitive-intelligence`.
- Individual performance management, compensation design, legal or employment-law questions: out of scope.

## Modes

Pick the mode from the request; combine when the problem spans several. Tell the user which mode you chose.

| Mode | Use when | Reference |
|---|---|---|
| 1. Alignment audit | strategy does not land in team work | [alignment-playbook](references/alignment-playbook.md) |
| 2. Operating rhythm | no or broken cadence, unclear ownership | [operating-cadence](references/operating-cadence.md) |
| 3. Org health check | whole-company diagnostic | [org-health](references/org-health.md) |
| 4. Change rollout | a change must be adopted | [change-management](references/change-management.md) |
| 5. Culture code | values, behaviors, culture health | [culture](references/culture.md) |
| 6. Company context file | context other work should read | [company-context](references/company-context.md) |

## Steps

1. Establish context. If a company context file exists, read it and ask only for what it does not cover; if it is older than 90 days, say so. If none exists and the task needs one, run mode 6 first (quick intake is enough).
2. Diagnose before prescribing. Collect the evidence the mode needs (goal files, meeting inventory, metrics, the five-person strategy question). Quote the user's own words; do not invent numbers. Missing data is `[data needed]`, not a guess.
3. Run the mode.

   **Mode 1: alignment audit.** (a) Strategy articulation test: ask five people from five teams for the single most important priority; all five agree is clear, 3-4 loose, fewer than 3 means fix the strategy before the cascade. The strategy must fit one sentence. (b) Map the cascade company to department to team to individual; each goal needs a parent. (c) Detect orphan goals, conflicting goals, coverage gaps:
   ```bash
   python3 scripts/alignment_checker.py --file okrs.json     # input format: --sample
   ```
   (d) Silos and communication gaps (decay, frequency, medium, trust). (e) Score alignment out of 50 across clarity, cascade, conflicts, coverage, communication. (f) Realignment: fix incentives before goals, re-cascade in a workshop not a memo, add shared guardrail metrics for conflict pairs. Open with where the company is heading, not with what is wrong.

   **Mode 2: operating rhythm.** Ownership chart (exactly one owner per function), weekly scorecard of 5-15 metrics with one owner and one numeric target each, meeting pulse with a fixed weekly leadership agenda, issue resolution (identify, discuss, solve; one owner, one action, one date), 90-day binary priorities (3-7 per person), communication calendar. Audit existing meetings and output meetings to add and to kill. Minimum starter pack for the first 30 days: ownership chart, 5-10 weekly metrics, the weekly meeting. Half an implementation is worse than none. Track goal progress with:
   ```bash
   python3 scripts/okr_tracker.py --input progress.json      # input format: --sample
   ```

   **Mode 3: org health check.** Eight dimensions, 1-10, traffic lights, cascade table:
   ```bash
   python3 scripts/health_scorer.py --metrics metrics.json   # thresholds: assets/health-profiles.json (editable)
   ```
   Edit the profile to the company's stage and sector first. Dimensions without data are excluded and listed, never scored as zero. End with at most 3 priorities, each with owner, action and deadline.

   **Mode 4: change rollout.** Five adoption stages (awareness, desire, knowledge, ability, reinforcement). Diagnose which stage is missing from the resistance statements, pick the calendar for the change type (process, organization, strategy pivot, culture), take a change inventory to avoid change fatigue, and plan how adoption is measured and the old way removed.

   **Mode 5: culture code.** Culture is what is rewarded, tolerated and celebrated. Turn each value (3-5) into an observable behavior that a new hire could see on day 30; the culture code must include who does NOT thrive here; run the five-area culture health check quarterly and share results; choose rituals by team size.

   **Mode 6: company context file.** One file, one location the user chooses, seven dimensions, `[not captured]` for unknowns, a 90-day refresh, read back and confirm at the end.
4. Name an owner and a date for every recommendation. Tell the user what you could not verify.
5. Distinguish quick wins (within a quarter) from structural change. Do not recommend adding a full rhythm on top of existing meetings; replace meetings first.

## Verification

- Alignment audit: the checker ran on the real goal file, every orphan and gap has a decision (connect, cut, assign owner), every conflict pair has a guardrail metric.
- Rhythm: every function has exactly one owner; scorecard has at most 15 metrics, each with one owner and one number; every priority is binary and at most 7 per person; meeting list shows what was added and what was removed.
- Health check: `health_scorer.py` ran with a stage-adjusted profile; missing data is listed; each red dimension has an owner, action and date.
- Change: each stakeholder group has an answer to "what is in it for me"; adoption metric and old-option removal date are set.
- Culture: each value has a behavioral anchor and passes the day-30 test; the code states who does not thrive.
- Context file: read back to the user and confirmed; dated and marked `fresh`.
- Anything not measured is labeled as such.

## Pitfalls

- Partial implementation (goals without the weekly check) creating theater without accountability.
- Starting with 30 metrics or 12 priorities per person.
- Shared ownership ("both own it").
- Adding meetings instead of replacing them.
- Fixing goals while leaving conflicting incentives in place.
- Treating resistance as a personality flaw instead of a missing stage.
- Announcing a pivot while still funding the old direction at the same level.
- Values on the wall that reviews and promotions contradict.
- Using shipped health thresholds as universal benchmarks.
- Leaders exempting themselves from the system they ask others to follow.

## Requirements

- Optional `python3` 3.11+ standard library for `scripts/alignment_checker.py`, `scripts/health_scorer.py`, `scripts/okr_tracker.py` (local JSON files only, no network, symlink inputs rejected). Examples in `assets/`.
- Goal and metric data as JSON; the user provides it. No paid service.

## References

- [references/alignment-playbook.md](references/alignment-playbook.md)
- [references/operating-cadence.md](references/operating-cadence.md)
- [references/org-health.md](references/org-health.md)
- [references/change-management.md](references/change-management.md)
- [references/culture.md](references/culture.md)
- [references/company-context.md](references/company-context.md)
