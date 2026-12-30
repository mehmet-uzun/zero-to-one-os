# Expert panel scoring

A multi-persona quality gate for high-stakes copy, run after the seven sweeps. One perspective misses what several catch.

## When

| Copy | Panel |
|---|---|
| Launch copy, pricing pages, high-traffic landing pages | Always |
| Sales pages, email sequences, ad copy | Recommended |
| Blog posts, social content, internal docs | Optional |
| Quick updates, minor edits | Skip |

## Panels by copy type

**Landing page:** conversion copywriter (clarity, CTA strength, benefit order), UX writer (scannability, cognitive load), target customer persona (does this speak to me, do I trust it), brand strategist (voice consistency, positioning accuracy).

**Pricing page:** conversion copywriter, skeptical buyer persona (hidden costs, which plan, proof), finance-minded decision maker (value metric, risk), UX writer.

**Email sequence:** email specialist (subject lines, opens and clicks), copywriter (hooks, story, persuasion), deliverability reviewer (spam triggers, misleading subjects), target customer persona (relevance, unsubscribe risk).

**Sales page or long-form:** direct-response copywriter (offer structure, objections, honest urgency), skeptical buyer persona (proof gaps, red flags), editor (flow, concision), search specialist only if the page must rank.

Build the target customer and skeptical buyer personas from the context file (personas, objections, customer language), not from imagination.

## Rubric (each persona, 1-10)

| Score | Meaning |
|---|---|
| 9-10 | Publish-ready, no meaningful improvement |
| 7-8 | Strong, minor tweaks |
| 5-6 | Functional with clear gaps, needs another pass |
| 3-4 | Significant issues, major revision |
| 1-2 | Fundamentally broken, rethink |

Every score comes with specific critiques: what to fix, where, why.

## Loop

1. Apply learned rejection patterns first (below): deduct their points before personas score.
2. Score with each persona.
3. Revise the lowest-scoring areas first.
4. Re-score. Pass when **every persona is 7 or higher and the average is 8 or higher**.
5. At most three rounds. If it still fails, deliver the best version with the honest scores and what holds it back. Never pad scores.

Round output:

```
## Round N: average X.X/10

| Persona | Score | Key critique |
|---|---|---|
| Conversion copywriter | 7 | CTA promises a demo, page never says what the demo covers |

Pattern deductions: [pattern name -N] or none
Top 3 weaknesses: ...
Changes made: ...
```

Show all rounds; the trail is part of the value. When comparing variants, score each through the full panel, rank them, and iterate only on the best.

## Independent scoring

Personas that see each other's scores anchor on them. When the host supports subagents, spawn one subagent per persona with only: the copy, the persona brief, the rubric, the relevant context-file sections, and the pattern deductions. Collect the scores, then revise in the main thread. Without subagents, score personas one at a time and write each score before reading the next persona's brief; note in the output that scoring was sequential.

## Rejection patterns file

Learned preferences live in the project at `.agents/copy-patterns.md` (create it only with the user's agreement and tell them when it changes).

When the user rejects or overrides panel-approved copy:
1. Ask why, or infer it from their edit.
2. Append a pattern:

```markdown
## [Pattern name]
- **Type:** rejection | preference | override
- **Copy types:** [landing, pricing, email, ...]
- **Rule:** [what to always or never do]
- **Example:** [the instance that triggered it]
- **Date:** YYYY-MM-DD
- **Deduction:** [-N points on the average, or on named personas]
```

3. Confirm: "Added pattern: [summary]. The panel will deduct [N] points when it appears."

Every scoring round reads the file and applies deductions before persona scoring, so known-bad patterns are penalized even when no persona notices them. Approvals need no entry unless they reveal a new positive preference.

## Feedback to the source

When the copy came from another skill or template, end with a short note for that source: what scored low (pattern with an example) and the rule that would have prevented it.
