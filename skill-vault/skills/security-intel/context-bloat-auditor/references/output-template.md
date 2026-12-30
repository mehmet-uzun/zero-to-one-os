# Output template (layout the audit subagent returns)

```
# Context bloat audit: <project>, <date>

Always-loaded stack: ~<N> tokens across <n> files (estimate: bytes / <divisor>)
Harness-reported figure: <N, or "not provided">
Drift since previous audit: <+/-N tokens, X fixed, Y new, or "no previous audit">
Findings: FAIL <a>, WARN <b>, INFO <c> | Contradictions: <d>
Not measured: <MCP tool count, dynamic cache evidence, ...>

## Contradictions (fix first, savings aside)
- <file A> says "<quote>" but <file B> says "<quote>": resolve toward <one>, delete the other.

## Ranked findings
| # | Saves (~tok/turn) | Level | Risk | Check | File:line | Evidence | Fix, and where it belongs |
|---|---|---|---|---|---|---|---|
| 1 | ... | FAIL | zero | cache hygiene | CLAUDE.md:12 | "Today's date is ..." | delete the line; the harness already provides the date |

## Skill-extraction candidates
- <content that matters only for one workflow>: move into a skill so it loads on demand.

## Passed checks
<one line listing the checks that passed>
```

Risk classes: zero (pure deletion of exact duplicates or dead content), low (compression or extraction with a clear trigger), medium (could change edge-case behavior; test after).

Filled example row:

| # | Saves | Level | Risk | Check | File:line | Evidence | Fix |
|---|---|---|---|---|---|---|---|
| 2 | ~2,400 | FAIL | low | instruction size | CLAUDE.md | 412 lines, ~4,100 tokens | move the deploy runbook (lines 120 to 260) into a skill; leave a one-line pointer |

Sorting: savings per turn divided by effort, highest first, inside each level. Findings about content a model does not read every turn (skill bodies, references) do not inflate the savings figure.
