---
name: prioritization-roadmap
description: "Rank features or initiatives with RICE, ICE, WSJF or MoSCoW against capacity, show sensitivity, build a now-next-later roadmap. TR: önceliklendirme, özellik sıralama, RICE puanı, gecikme maliyeti, yol haritası, roadmap iletişimi"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Prioritization and roadmap

Rank candidate work with an explicit, honest method, then turn the ranking into a roadmap that fits real capacity and can be explained to each audience. The goal is a defensible order plus a stated cost: what gets cut, and how fragile the ranking is.

## When to use

- Backlog or feature-request list needs an order before quarterly planning.
- Choosing between a few options under time, team or dependency limits.
- Debate between stakeholders that needs a transparent scoring basis.
- Turning a ranked list into a Now / Next / Later, timeline or theme roadmap, and writing it up for executives, engineers or customers.

## When not to use

- Deciding what problem to solve (discovery work) or writing the requirements of one item.
- Company-level OKR cascades, project schedules or risk registers.
- Release notes or changelogs generated from commit history.

## Steps

1. **Gather and clean the list.** Sources: customer feedback and tickets, sales blockers, engineering and tech debt, strategic initiatives. One row per outcome, not per implementation idea; merge duplicates; note each item's goal or KPI link. Items with no link to a goal are cut candidates.
2. **Choose the framework** from context (table in [references/frameworks.md](references/frameworks.md)):
   - Reach is measurable and customer-facing: RICE.
   - Cost of delay is quantifiable (deadlines, seasons, regulation, competitor moves): WSJF, alongside RICE.
   - Few options or brainstorming: ICE, quick.
   - Several stakeholder groups, fixed scope: MoSCoW.
   - Incommensurable criteria: weighted multi-criteria scoring.
3. **Ask the cost-of-delay question** for every item: if it slips a quarter, does the loss grow or stay flat? Record the answer next to the score.
4. **Score with reasons.** Every factor gets a number and a one-line reason with its evidence (data, interviews, analogy). Never output a bare score. Mark guessed factors as low confidence.
5. **Compute.** For RICE use the script (stdlib):
   ```bash
   python3 scripts/rice_prioritizer.py sample                       # writes sample_features.csv
   python3 scripts/rice_prioritizer.py features.csv --capacity 15   # person-months per quarter
   python3 scripts/rice_prioritizer.py features.csv --output json
   ```
   Columns: `name,reach,impact,confidence,effort[,description]`, optionally `user_value,time_criticality,risk_reduction,job_size` (1-10) to add a WSJF column. Impact, confidence and effort accept the labels in the framework reference or plain numbers. A template is in [templates/rice_input_template.csv](templates/rice_input_template.csv). Without Python, compute by hand in a table.
6. **Read the portfolio.** Quadrants: quick win (high impact, low effort), big bet, fill-in, money pit. Check effort concentration (not all XL), strategic gaps (a goal with no item), and the balance against roughly 40% quick wins, 30% big bets, 20% fill-ins, 10% buffer.
7. **Cross-check with WSJF when delay matters.** Run WSJF next to RICE. A large rank gap between the two is a finding: report both orders and what each assumes.
8. **Run the sensitivity check.** "What if our estimates are 2x wrong?" The script shocks one estimate at a time (effort x2, reach / 2, impact or confidence one step lower) and lists items that leave the top 3, plus adjacent pairs whose scores are within 2x. If a one-step change flips the order, say so and present those items as a tier, not a strict ranking. Do not claim precision the inputs do not have.
9. **Fit to capacity.** Keep 20% of capacity free for unknowns and interrupts (`--buffer 0.2` default). Fill quarters in rank order; an item bigger than a quarter is split or flagged. Q1 usually takes the top quick wins plus one or two big bets.
10. **Name the cut.** For every roadmap item write what is not done because of it (opportunity cost), and for every big bet a kill criterion: the signal and threshold that would show in 90 days it was the wrong bet.
11. **Build the roadmap** in the format that matches certainty: Now / Next / Later for uncertainty, timeline for fixed dates, theme-based for outcome alignment ([references/roadmap-formats.md](references/roadmap-formats.md)). Then reframe it per audience: executives (outcomes, risks, decisions needed), engineering (scope, sequencing, dependencies, blockers), customers (value and timing window, available now versus upcoming).
12. **Validate before sharing.** Top items trace to strategic goals; dependencies checked between items; effort validated with engineering; stakeholders reviewed for blind spots; owner and review date set (revisit quarterly, track actual versus estimated effort).

## Output skeleton

```markdown
# Prioritization: <scope>, <date>
Method: <RICE | WSJF + RICE | ICE | MoSCoW>, capacity <n> person-months/quarter, buffer 20%

| Rank | Item | Score | Reach | Impact | Confidence | Effort | Reason per factor | Cost of delay |
|---|---|---|---|---|---|---|---|---|

Portfolio: <quick wins / big bets / fill-ins / money pits>
Sensitivity: <what flips, which pairs are within 2x>
WSJF cross-check: <rank gaps and why>

## Roadmap (<format>)
Now / Next / Later (or quarters or themes) with owner and success metric per item

## Cut list
- <item shipping> displaces <named work>

## Kill criteria (big bets)
- <metric, threshold, 90-day check, action if missed>
```

## Verification

- Each score has a written reason per factor; guessed inputs are marked.
- The sensitivity result is stated in the deliverable, not only computed.
- Quarter totals do not exceed capacity minus buffer; oversized items are flagged.
- Every roadmap item has a named cut and traces to a goal or KPI.
- Script output reproduced a hand check of the top item (recompute one score manually).

## Pitfalls

| Pitfall | Prevention |
|---|---|
| False precision: ranks 4 and 5 differ by 3% | Tier items when scores are within 2x; show the sensitivity result |
| Everything is "Must" or "massive" | Force a quota per bucket; require evidence for top ratings |
| Reach inflated to win | Require the data source for reach |
| Platform and tech-debt work always loses | Reserve explicit capacity (about 20%) outside the scored list |
| Ignoring dependencies | Map them before filling quarters |
| Roadmap read as a promise | Mark Later as non-commitment; use Now / Next / Later when uncertain |
| Solution-first items | Rewrite as the outcome, then score the options |
| Score without a reason | Reject the row until each factor has one |

## Requirements

`python3` (stdlib only) for `scripts/rice_prioritizer.py`; optional. No paid service or key.

## References

- [references/frameworks.md](references/frameworks.md): RICE, value-effort, ICE, WSJF, MoSCoW, Kano, selection table.
- [references/roadmap-formats.md](references/roadmap-formats.md): formats, templates, audience framing, quality checklist.
- [templates/rice_input_template.csv](templates/rice_input_template.csv): input sample.
