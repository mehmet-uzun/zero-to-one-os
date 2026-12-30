# Approach and premise templates

## Premises (user confirms each)

```
PREMISES
1. <statement> : agree / disagree?
2. <statement> : agree / disagree?
3. <statement> : agree / disagree?
```
If a premise is rejected, revise the understanding and loop back before proposing approaches.

## Approach block

```
APPROACH A: <name>  (minimal viable)
Summary:    <1-2 sentences>
Appetite:   small | medium | large   (a budget to hold, not an estimate)
Risk:       low | med | high
Pros:       <2-3 bullets>
Cons:       <2-3 bullets>
Reuses:     <existing code, dependency or pattern>
Rabbit holes: <parts most likely to blow up scope>

APPROACH B: <name>  (ideal architecture)
...
APPROACH C (optional): do nothing / use what exists
...

RECOMMENDATION: <X> because <one-line reason>.   (or: none clears the bar, because ...)
```

Rules: at least two approaches; one minimal, one ideal; every figure marked as an estimate when evidence is thin.

## Search-first matrix

| Signal | Action |
|---|---|
| Exact match, maintained, permissive licence | Adopt |
| Partial match, good base | Extend (thin wrapper) |
| Several weak matches | Compose 2-3 small pieces |
| Nothing suitable | Build, informed by what the search showed |

Search order: repo (`rg`), installed dependencies, package registry, MCP servers, skill catalog, public code search. State which channels were unavailable.

## Approval request fields (when asking for a go-ahead)

- Confidence (0-1) and the reason for it.
- What the agent is waiting on from the user.
- Independent questions collected into one call.
