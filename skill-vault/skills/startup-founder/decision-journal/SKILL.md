---
name: decision-journal
description: "Frame, decide and log one decision with a revisit date: should I, hard call, decision log, decision post-mortem, cooling-off lock. TR: X yapmalı mıyım, zor karar, karar kaydı, yeniden bakış tarihi, karar sonrası değerlendirme. Not for idea go/no-go or option ROI."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Decision journal

Take one decision from a vague "should I" to a stated call, write the rationale, the success and kill criteria (before deciding), and the preserved dissent into a durable archive, then close the loop at the revisit date by scoring the decision against what was written beforehand. Making the decision and logging it are the same act.

## When to use

- A single personal or team decision needs to be framed, argued through and recorded: "should I...", "stuck on a decision", "hard call", "log this decision".
- A past decision reached its revisit date, a kill criterion fired, or you want a decision post-mortem scored against the original criteria.
- A decision was made under pressure and needs an optional cooling-off lock, or an approved decision needs a 12-week execution skeleton.
- You want a read-only list of stale decisions (revisit date passed, kill criterion triggered, lock expired).

## When not to use

- Whether a product idea is worth building (verdict on the idea itself): use `idea-stress-test`.
- Comparing investment or spend options by ROI, NPV or payback: use `capital-allocation`.
- Attacking an existing plan from a separate context: use the `plan-red-team` agent.
- Modeling uncertain futures with numbers: use `scenario-planning`.
- Interviewing someone about a plan until understanding is shared: use `plan-grilling`.

## Requirements

- No paid service. Optional: `python3` (standard library only) for `scripts/stale_decisions.py` and `scripts/decision_matrix.py`.
- The archive lives OUTSIDE the skill folder, because updates and reinstalls overwrite anything saved inside it. Default `${DECISION_JOURNAL_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/decision-journal}`. Create it on first use. If an older archive exists inside a previous skill folder, move its files into `<archive>/records/` before writing anything new.

## Archive layout

```
<archive>/
  INDEX.md                      one line per decision, append-only
  records/YYYY-MM-DD-<slug>.md  approved record (front matter + body), the only layer loaded in later sessions
  reviews/YYYY-MM-DD-<slug>.md  post-mortems
  raw/YYYY-MM-DD-<slug>.md      optional full working notes, reference only, never auto-loaded
```

Records are append-only. A decision is never deleted, only superseded (`superseded_by`). Templates for every file are in [references/templates.md](references/templates.md).

## Steps (decide mode)

1. **Frame.** Get in one sentence: the decision, the owner, the stakes (low/medium/high), the deadline, the door type (one-way or two-way), the constraints (time, money, people) and the explicit assumptions. Require at least two real options plus "do nothing". If any item is missing, ask; do not proceed on vague framing. Verify: the frame fits on one page and names a deadline or "open".
2. **Capture the first instinct.** Ask "if you had to decide this second, what would you pick?" and record the answer verbatim BEFORE any analysis. It is the baseline for spotting rationalization later.
3. **Triage the questions.** Classify the decision (money, hire or partner, product or launch, pricing, stuck or avoided, recurring, customer-facing, one-way door) and pick 6 to 8 questions from [references/question-bank.md](references/question-bank.md). Tell the user which ones and why. More than 8 produces analysis paralysis, which this skill exists to prevent.
4. **Walk the questions.** One at a time (or in a tight cluster if the user prefers to write fast). Capture answers in the user's own words. Evidence discipline: a summary, an old decision record or a panel output is not new evidence; only observations, measurements and explicit statements count. Label each claim as a declared decision or an inferred opinion, and do not treat attention (what the user keeps reading about) as conviction.
5. **Pre-commit the criteria.** Before the call, write 2 to 3 measurable success criteria (metric, threshold, date) and the 90-day kill criteria (what signal means this was the wrong call, and the action if it fires). For hard calls also draft the announcement (see [references/hard-call.md](references/hard-call.md)). These are copied unchanged into the record and later used for scoring.
6. **Reach a call.** State one of: decide now; decide smaller (split into 2 or 3 smaller decisions); wait (name the exact information or event that would change the answer and a date); no decision needed; wrong decider (name the right one). No hedging words ("lean toward", "probably"). If the call differs from the first instinct, the rationale must say why.
7. **Preserve dissent.** Record the strongest opposing argument, and any objection raised by anyone, word for word. Do not summarize it away; it is scored at review.
8. **Check conflicts.** Scan active records for: a rejected option that is being reopened (`DO_NOT_RESURFACE`), two active decisions on the same topic with different conclusions, the same action owned by different people. Surface conflicts as: supersede the old one, merge, or defer to the owner. Details in [references/lifecycle.md](references/lifecycle.md).
9. **Write the record.** Save `records/<date>-<slug>.md` from the template, append one line to `INDEX.md`, and show the entry plus the archive path in chat. Pick the revisit date by when consequences become visible: tools and processes 30 days; products and launches 30 to 60 days after launch; strategy and positioning 90; hires and partnerships 90 to 180. Write what to look at on that date.
10. **Offer follow-ups.** Cooling-off lock (optional), 12-week execution skeleton, a calendar or `/loop` reminder for the revisit date, and a stale-decision hook (see below). Never schedule or write outside the archive without the user's say.

Verification for the decide mode is at the end of this file.

## Other modes

| Mode | Trigger | What to do |
|---|---|---|
| Hard call | every option hurts (layoff, shutting something down, ending a partnership, pivot) | Run [references/hard-call.md](references/hard-call.md) before step 6: reversibility test, 10 minutes / 10 months / 10 years, outside-successor test, stakeholder impact table, announcement-first test, who-hears-first order. |
| Freeze (optional) | one-way door or a call made under pressure | Add `frozen_until` to the record (default periods in [references/lifecycle.md](references/lifecycle.md)); while frozen, decline to re-litigate unless a kill criterion fires; log every early release with its reason. |
| Execute | an approved decision needs an operating plan | Derive 3 to 6 workstreams with owners, then 12 weekly milestones backward from the 90-day checkpoint; copy the kill criteria into a watch list checked at day 30, 60 and 90. Template in lifecycle.md. |
| Review (post-mortem) | revisit date, kill criterion fired, or decision reversed | Run [references/post-mortem.md](references/post-mortem.md): score against the pre-written criteria, re-score the dissent, compare first instinct with final call, blameless 5 whys, owned change register. |
| Stale scan | session start, weekly, or "which decisions need a look" | `python3 scripts/stale_decisions.py --dir <archive>` lists records past revisit, with a fired kill criterion, or with an expired lock. Read-only. |
| Weighted matrix | 3 or more options against several criteria | `python3 scripts/decision_matrix.py --file matrix.json` ranks options and tests whether the winner survives weight changes of 10 to 30 percent. Use as a thinking aid, not as the decision. |

## Optional stale-decision hook

`scripts/stale_decisions.py --hook` prints a SessionStart `additionalContext` JSON with the stale list and prints nothing when there is nothing stale. It only reads the archive index and records, writes nothing, never touches the network and exits 0 on any error. Wiring it as a hook is the user's choice; an example snippet is in lifecycle.md. For a reminder on the revisit date itself, use an external scheduler.

## Verification

- The record has every required front matter field (`id`, `date`, `status`, `reversibility`, `stakes`, `revisit`) and the body has first instinct, call, rationale, success criteria, kill criteria, dissent and the revisit note.
- Success and kill criteria were written before the call and contain a metric, a threshold and a date.
- `INDEX.md` has the new line and its revisit date matches the record.
- `python3 scripts/stale_decisions.py --dir <archive> --today <revisit date>` lists the new record (proves it parses) and prints no warnings.
- For a review: every criterion row is scored met or not met from actual data, not from memory.

## Pitfalls

- Debating options before the question is locked. Frame first.
- Skipping the first instinct, then rationalizing it with analysis.
- Writing success criteria after seeing results. Criteria edited later invalidate the review; record changes as a new dated line instead.
- Treating a reversible decision as irreversible. That is avoidance, not rigor.
- Waiting for "enough data" on a call that will never feel certain. Name the specific information that would change the answer and a date, or decide.
- Letting the archive become the thing that is maintained instead of the decisions. Small decisions get a 5-line record.
- Quoting the dissent from memory. Keep the exact words.
- A lock that nobody can break. A fired kill criterion always releases it.

## References

- [references/question-bank.md](references/question-bank.md): triage categories and question bank
- [references/hard-call.md](references/hard-call.md): no-good-option decisions
- [references/lifecycle.md](references/lifecycle.md): conflicts, freeze, execution plan, hook example
- [references/post-mortem.md](references/post-mortem.md): scoring and blameless analysis
- [references/templates.md](references/templates.md): record, index, review and matrix input templates
