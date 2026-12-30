# Optional panel pre-screen (evolutionary variants)

Use only for pre-launch filtering of copy variants when no traffic exists. A panel score is not performance evidence and never replaces a real test. Real-traffic validation always follows.

## Method
1. Pick one element (headline, description, hook). Define the panel as five isolated subagents with different lenses, for example: a skeptical buyer ("do I believe this?"), a target-persona buyer ("would I stop and click?"), a conversion specialist ("clear, specific, action-driving?"), a senior copywriter ("compelling, differentiated?"), the account owner ("would I put my name on it?"). Replace lenses with the real personas from the corpus where possible.
2. Round 1: write 10 variants. Each judge scores every variant 0-100 on: scroll-stopping, clarity in three seconds, click-worthiness, relevance to likely intent, differentiation. Score all variants in one subagent call per judge, not one call per variant. Average the judges; keep the top 3.
3. Round 2 (evolution): analyze why the top 3 won, write 10 new variants pushing those patterns, score, keep top 3.
4. Round 3 (only if the best is below the threshold, default 80): target the weakest dimension, keep the top 1.
5. Cross-breed only after each element has a winner: combine winners into 5 complete ads and score them as units.
6. Stop at the threshold or after 3 rounds. If 3 rounds do not reach it, the problem is positioning, not wording.

## Output
`experiments.json` (variants, per-judge scores, averages, top picks per round), a short report with winner rationale and two runners-up, and the optimized copy.

## Gates
Below 70: do not ship, something fundamental is wrong. 70-79: one more round on the weakest dimension. 80+: shippable for a real test.

## Pitfalls
- High clarity with low trust hides inside a good average: read the dimensions.
- Judges that share one context agree with each other: isolate them.
- Over five rounds optimizes noise.
- Panel winners still go through the claim ledger.
- Uses local subagents; if an external model API is wanted instead, it is a paid optional dependency, state the cost first.
