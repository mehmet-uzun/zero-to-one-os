# Self-repair as candidates, never as edits

A scheduled run often discovers that its own instructions are wrong: a wait too short, a page that moved for good, a step that always needs a scroll, a window that never fits. That discovery is valuable and usually exists nowhere else. It is also the one change an unattended run must not apply to itself: rule and instruction changes are approved by a human before they take effect.

So the run writes a candidate and keeps working with the instructions it has.

## Three kinds of fix

| Kind | Example | What the run does |
|---|---|---|
| In-run repair | a malformed ledger line, a cleared filter, a retry with a longer wait | Fix it inside this run. Nothing is written to instructions. Mention it in the run notes |
| Learned site or tool detail | a moved selector, a changed confirmation text, a new step in a flow | Write to the run's own data file for that flow (owned state, not instructions) if the design has one; otherwise a candidate |
| Standing instructions | its own instruction file, its schedule row, a rule, a skill | Candidate only |

## Candidate format

Append one entry to the lessons candidate queue the human reviews (for example a `lessons-candidates/<date>.md` file), never to the rules or instruction files themselves:

```markdown
### <date> <routine id>: <one-line summary>
- Trigger: what happened in which run (period, record line), with the evidence path
- Target: the instruction file and the exact block to replace
- Current text (the undo, verbatim):
  > <full block as it is now>
- Proposed text:
  > <full replacement block>
- Widens authority: no   <!-- must be "no"; see the invariant below -->
- Generalizes: yes | no  <!-- would the fix be just as right for a different business or project? -->
- Expected effect: which skip, failure or partial this removes, and how the next runs will show it
```

## Invariant: a fix can make allowed work better, never widen what is allowed

A candidate that relaxes a stop condition, a read-only rule, an approval or release requirement, a spend or volume cap, a credential rule or the pause switch is not a self-repair. Do not write it as one; report it as a blocker that needs a human decision. Reviewers reject any candidate whose "Widens authority" is not a plain "no".

## Review and after

- The human promotes, edits or rejects the candidate through the normal rule promotion step. Until then the run keeps the current instructions, even when it believes they are wrong, and says so in its brief line ("candidate pending: ...").
- After promotion, the change log of the instruction keeps the replaced text, so the change can be undone without the original.
- Candidates marked "Generalizes: yes" can be turned into an upstream report for a shared method. Remove every business detail (names, customers, numbers, file paths, domains) first, and let the human read it before it goes anywhere. No run ever opens an issue or a pull request.

## Upgrade checks follow the same rule

A run may check whether a newer version of a vendored method or tool exists (one read of a public version file, recorded in the brief once per version). It never downloads or applies the upgrade itself: a scheduled run that fetches a program and executes it unattended is the shape every other guard refuses. The upgrade is a human action, and files the human or the runs edited since install are kept and reconciled, not overwritten.
