# Verdict and comparison templates

## Per-spike README

```markdown
# 001: <slug>

Question (Given / When / Then): ...
Approach: <what was built, in two sentences>
How to run: <one command>

## Verdict: VALIDATED | PARTIAL | INVALIDATED
Evidence: <exact command, output or measurement>
What worked: ...
What failed or surprised us: ...
Constraints (PARTIAL only): ...
Recommendation: ship / adjust / avoid; next production step
```

## Head-to-head (comparison spikes 002a / 002b)

Keep inputs equal and measure the same dimensions.

| Dimension | Approach A | Approach B |
|---|---|---|
| Quality on the same input | ... | ... |
| Setup complexity | ... | ... |
| Performance on the same input | ... | ... |
| Edge cases handled | ... | ... |
| Dependency health (release, docs, license, install friction) | ... | ... |

Winner for this use case: ... ; the other wins when: ...

## Dependency health check

Last release or commit date, documentation quality, license, installation friction (system packages, native builds), number of maintainers, open issues that match your case.

## Frontier candidates

| # | Candidate | Given / When / Then | Why it matters |
|---|---|---|---|
| F1 | integration of 001 and 003 | Given output of spike 001, when fed to spike 003, then ... | never tested together |
