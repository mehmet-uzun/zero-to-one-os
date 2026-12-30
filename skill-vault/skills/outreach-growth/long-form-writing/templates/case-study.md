# Format: case study

For proof and sales enablement (a customer result) or a portfolio piece (a project the author led). Structure: context, action, result.

## Gate

```bash
python3 scripts/content_gates.py case.md --format case-study
```

Defaults: at least 600 words, paragraphs up to 150 words, at least 1 image (before/after, key screen, results chart).

## Skeleton

```markdown
# How [customer or team] [achieved result] with [method]

## Quick facts
- Who: [customer type or team; named only with permission]
- Role: [the author's or vendor's role]
- Timeline: [duration]
- Team: [composition]
- Result: [one line, with the real metric]

## The problem
Business context, user pain, the goal with a metric, constraints.

## The approach
Research done, options considered, decisions made and why.

## The solution
What was built or changed, with visuals and captions.

## Results
| Metric | Before | After | Change |
|---|---|---|---|
Timeframe of measurement and the source of each number.

## Learnings
What worked, what would be done differently, unexpected challenges.

## What's next
```

## Rules

- Every number comes from the customer, an analytics export or the project record; state the measurement window.
- Name customers, logos and people only with written permission; otherwise describe them ("a 40-person logistics firm").
- Make the author's or vendor's specific contribution clear.
- Be honest about what did not work; it makes the result credible.
- Length: 3-5 minutes to read for a portfolio; up to 10 for a sales case.

## Citation style

Source note under the results table (export, report, date). Quotes attributed with role and permission.
