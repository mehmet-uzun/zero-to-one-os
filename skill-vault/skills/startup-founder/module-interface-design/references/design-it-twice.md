# Design It Twice

Use when exploring alternative interfaces for a chosen deepening candidate. The first idea is unlikely to be the best, so produce several radically different ones in parallel and compare. Vocabulary: [../SKILL.md](../SKILL.md); dependency categories: [deepening.md](deepening.md).

## Process

1. Frame the problem space for the user before spawning anything: constraints any interface must satisfy, the dependencies and their category, and a rough illustrative sketch that makes the constraints concrete (not a proposal). Show it, then proceed immediately; the user reads while the sub-agents work.
2. Spawn 3 or more sub-agents in parallel (the `feature-blueprint-architect` agent fits, when available; otherwise a general-purpose subagent). Give each a separate technical brief: file paths, coupling details, dependency category, what sits behind the seam, plus the vocabulary from SKILL.md and the project's `GLOSSARY.md` so names stay consistent. Give each a different constraint:
   - Agent 1: minimize the interface, 1 to 3 entry points, maximum leverage per entry point.
   - Agent 2: maximize flexibility, many use cases and extension.
   - Agent 3: optimize for the most common caller, make the default case trivial.
   - Agent 4 (if relevant): design around ports and adapters for the cross-seam dependencies.
3. Each sub-agent returns:
   1. The interface: types, methods, parameters, plus invariants, ordering and error modes.
   2. A usage example showing how callers use it.
   3. What the implementation hides behind the seam.
   4. Dependency strategy and adapters.
   5. Trade-offs: where leverage is high and where it is thin.
4. Present the designs one at a time, then compare them in prose by depth (leverage at the interface), locality (where change concentrates) and seam placement.
5. Give your own recommendation: the strongest design and why; propose a hybrid if elements combine well. Be opinionated, not a menu.

Treat sub-agent output as proposals to review, not as decisions.
