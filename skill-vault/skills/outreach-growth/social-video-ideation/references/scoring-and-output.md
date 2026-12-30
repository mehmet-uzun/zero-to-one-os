# Scoring and output contract

Scores are production-priority judgments to one decimal, never view forecasts.

Virality /10: audience breadth and urgency 25%, novelty or contrarian tension 20%, emotional or economic stakes 20%, shareability and identity value 20%, visible proof 15%. 9-10 broad consequential desire, sharp angle, concrete stakes, strong proof; 5-6 useful but familiar or narrow; 1-2 unclear viewer or commodity advice.
Three-second hook /10: immediate clarity 30%, specificity 25%, tension or curiosity 20%, credibility 15%, payoff alignment 10%. 9-10 instantly understood, specific, consequential, credible and repayable; 1-2 vague or disconnected from the body.
Payoff confidence /10 (internal): can the available proof and three bullets fully resolve the hook?
priority = virality x 0.40 + hook x 0.40 + payoff x 0.20. Rank by usefulness to the viewer, evidence strength, hook clarity and the user's outcome hierarchy; keep topic variety when scores nearly tie.

## Output table (exact columns unless asked otherwise)
| Rank | Topic | Five-second overlay / hook | Virality /10 | 3-sec hook /10 | Three talking bullets | Complete payoff / proof | CTA |
Rules: one hook per row, understandable without audio, on screen about five seconds; exactly three bullets (context or stakes, mechanism or tactic, result or application) separated by line breaks; the payoff cell holds the proof requirement, source link and claim caveat and resolves the literal hook promise; CTA as `KEYWORD -> destination`; no predicted views; no extra columns; after the table only a one-line recording-order recommendation. `python3 scripts/idea_score.py ideas.json --table` renders it.

## Final checks
Every idea net-new or marked refreshed; every hook has a complete payoff; three bullets per row; every number has a proof path or caveat; every source link points to the real basis, not a search result; CTAs use the configured keyword; sorted by recording priority; public output contains no private names, metrics, paths or customer data unless the user supplied them for that output.
