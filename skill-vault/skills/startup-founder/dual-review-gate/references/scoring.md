# Scores, only on explicit request

The gate is qualitative: PASS, FAIL or NOT_VERIFIABLE per criterion and APPROVED, REVISE or BLOCKED per reviewer. Words such as "review", "evaluate", "check" or "gate" do not ask for a number. Add a score only when the user asks for a score, grade, rating, points or a numeric scale.

## If the user supplies a scale

Follow it. Every point must trace to evidence. Do not award credit for absent evidence and do not penalize criteria outside the original goal. Still list the highest-impact gaps and fixes: a number alone is not a review.

## Default: two axes and a fixed matrix

A single 1-5 score drifts to "4" because it mixes how hard the task was with how well it was done. Rate the two separately, then read the result from the matrix. Do not pick the number first.

**Ambition** (what was attempted, not how well):
- Low (1): routine, familiar, little risk of failure. If success was certain before starting, it is not High.
- Medium (2): meaningful work with novelty or challenge; partial failure was possible.
- High (3): unfamiliar, ambitious or high-stakes; complete failure was possible.

**Execution** (quality of the output, independent of ambition):
- Poor (1): major failures, incomplete, wrong, or does not meet its own criteria.
- Adequate (2): done, but with gaps, shortcuts or missing rigor.
- Strong (3): thorough; no obvious improvement left undone within scope.

| | Poor | Adequate | Strong |
|---|:---:|:---:|:---:|
| Low ambition | 1 | 2 | 2 |
| Medium ambition | 2 | 3 | 4 |
| High ambition | 2 | 4 | 5 |

Properties: low ambition caps at 2; a 5 needs both high ambition and strong execution; bold failure scores 2; the most common honest score for solid work is 3.

## Mandatory devil's advocate

Before stating the score, write all three:

1. **Case for lower:** what was easy, avoided or less ambitious than it looks; would a skeptical reviewer accept the axis ratings?
2. **Case for higher:** what was genuinely hard or exceeded the plan?
3. **Resolution:** if either case shows an axis was mis-rated, re-rate it and read the matrix again. The final justification must answer at least one point from each case.

Fewer than three sentences across the three parts means the exercise was skipped.

## Output

```text
Score: <1-5> (ambition <Low|Medium|High>, execution <Poor|Adequate|Strong>)
Lower: ...
Higher: ...
Resolution: ...
Top gaps: <highest-impact unmet criteria with one fix each>
```

If the user keeps a score history, check the last five entries: four or more identical scores means anchoring; say so.
