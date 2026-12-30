# Loop spec template

Fill every part. A loop missing its self-check, its state or its stop rule is a way to do the wrong thing on a schedule. First confirm it should be a loop at all (SKILL.md Step 0): recurring, signal-driven, and not requiring human judgment to set direction each run.

## Blank template

```markdown
### The <name> loop
- **Check cadence**: <how often it looks; match signal speed>
- **Acts when**: <what must be true to actually do something, versus check and skip. Most runs should skip.>
- **Purpose**: <the ONE outcome this loop exists to move>
- **Goal check (machine-decidable)**: <command or measurement, plus the boundary: what it must not do>
- **Mechanism**: <Stop hook | session scheduler | external scheduler | workflow | headless wrapper>
- **Loop body**:
  1. <read fresh state, diff against last run>
  2. <identify what crossed the action condition>
  3. <act once, bounded and reversible, or stage a draft>
- **Self-check**: <is the signal real or noise, seasonality, a measurement bug? Is the sample big enough?>
- **State / idempotency**: <last-run marker, dedupe key, cooldown, handled set>
- **Stop / bail-out**: <terminal states, caps, no-progress rule, error path, human checkpoint, manual off switch>
- **Output**: <file, staged draft, notification, report, and who reads it>
```

## Fill-in questions (answer in order)

1. What outcome does this protect or grow? (Purpose)
2. How fast does that signal actually change? (Check cadence)
3. What must be true before it is worth acting? (Acts when)
4. What does it read and what does it produce each run? (Loop body, Output)
5. What would make it act on a false signal? (Self-check)
6. What must it remember so it does not repeat itself? (State)
7. When should it stop, skip or hand off? (Stop)

If 5, 6 and 7 cannot be answered concretely, the loop is not ready to run.

## Worked example

```markdown
### The first-call activation loop
- **Check cadence**: Daily
- **Acts when**: A user who signed up 48 hours ago has made no successful call and is not already in this sequence.
- **Purpose**: Raise the share of new signups reaching first value.
- **Goal check**: Count of users with a first successful call among the cohort, read from server logs; must not email users who already called.
- **Loop body**:
  1. Pull the cohort from about 48 hours ago and their first-call status.
  2. Filter to zero successful calls and no active nudge.
  3. Stage a targeted "get your first call working" message for review.
- **Self-check**: Is "no call" a real gap, or are calls firing but not logged? Confirm against server logs first.
- **State / idempotency**: Track who entered the sequence; suppress anyone who has called since; one nudge per user per stage.
- **Stop / bail-out**: After 2 nudges with no call, stop and route to a re-engagement process; skip the run if the events pipeline looks stale.
- **Output**: Staged messages and a daily count of new activations.
```

The self-check guards against a measurement gap messaging active users, the state stops re-nagging, and the stop caps attempts and hands off.

## Ship checklist

- [ ] All parts filled, especially self-check, state and stop.
- [ ] Cadence matches signal speed.
- [ ] Designed so most runs do nothing.
- [ ] Anything that spends or publishes has a human checkpoint.
- [ ] State prevents double-acting.
- [ ] An error path exists (stale data is reported as stale) and a manual off switch.
- [ ] First run was done by hand or as a dry run; running it twice is a no-op.
- [ ] The report names how to stop it (job id or equivalent).
