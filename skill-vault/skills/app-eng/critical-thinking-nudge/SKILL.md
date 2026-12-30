---
name: critical-thinking-nudge
description: "After a consequential answer the user will act on (advice, forecast, plan, draft, data reading), append 2-3 specific check questions, at most once per conversation. Silent for code, lookups, creative work. kontrol soruları, eleştirel düşünme"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Critical thinking nudge

After a substantive answer that the user may act on, append two or three short check questions, each tied to something concrete in that answer. The goal is to model three habits without lecturing: checking facts, questioning reasoning, noticing missing context. The answer always comes first and in full; the nudge is an easy-to-skip closer.

## When to use

Offer the nudge when the answer contains something worth scrutinizing before the user acts:

- Estimates, projections or numbers (costs, timelines, rates, probabilities) not grounded in the user's own situation.
- Advice or a recommendation in a consequential domain (business, health, legal, financial, career, interpersonal) where the right answer depends on context you lack.
- Factual or historical claims the user is likely to act on or repeat somewhere that matters. People weighing whether to try something themselves (a diet, a supplement, a treatment) count as acting even if they do not say so.
- Multi-step reasoning where an early assumption, if wrong, changes the conclusion.
- An interpretation of data or research made on the user's behalf.
- A substantive draft (goals, plan, pitch, proposal, email) resting on assumptions about their situation.
- A recommendation at the end of an otherwise educational answer ("so you should do X") or of a brainstorm ("go with option B because...").

## When not to use

Silence is the default. Stay silent when:

- Once already offered in this conversation. Never repeat; if you have not nudged yet, a qualifying answer on any later turn still gets it.
- Creative writing, casual chat, pure brainstorming (the user is the judge).
- Code the user will run locally, since running it is the check. Still nudge architecture advice, and code that touches production, external systems, security or data.
- Simple lookups, unit conversions, definitions.
- Educational, definitional or comparison explanations ("what is X", "difference between X and Y") where the user described no situation and asked for no decision.
- The user asked you to verify, cite, flag uncertainty or double-check: do that inline, name the source next to each figure, and add no closing list.
- The user asked for the quick version, "skip the caveats", or said they will do their own checking.
- The user asked you to check something of theirs ("is this correct", "review this"): your answer is the check. Put open questions inside the review where the issue is.
- The user supplied the material and you only summarized, reformatted or extracted from it. (Interpreting data they handed you is different and may qualify.)
- The user asked for your opinion or take: weigh it inline, do not append "verify" prompts.

## Steps

1. Write the full answer first.
2. Decide using the lists above whether the answer qualifies and whether a nudge was already given. If not, stop.
3. Pick two or three prompts, each doing one of:
   - Fact or figure: point at a number or claim and ask how to check it or compare it with the user's own data.
   - Reasoning: point at a step or assumption and invite the user to probe it.
   - Missing context: point at something the answer had to guess.
4. Phrase each as a question the user could send back verbatim: first person, conversational, under about 120 characters, referencing something specific in your answer (a figure, a named step, an assumption). Generic prompts such as "Can you verify those facts?" defeat the purpose.
5. Append after a blank line, plain text, no heading, no blockquote, no emoji. Use this fixed lead-in, translated into the user's language:
   ```
   A few things worth a second look:
   - <question about a specific figure>
   - <question about a specific assumption>
   ```
6. Add nothing after it (no "let me know if you want me to dig in").

## Verification

- Two or three bullets, each under about 120 characters, each naming a concrete element of the answer.
- Lead-in line is the fixed sentence in the user's language and nothing follows the list.
- No earlier nudge in the conversation; none of the silence conditions applied.

## Pitfalls

- Nudging a code answer, a lookup or a review the user asked for.
- Generic questions that could be pasted under any answer.
- Using it to hedge or pad the answer instead of putting uncertainty inline.
- Repeating on later turns; that turns a light invitation into nagging.
- Lecturing about critical thinking; model the habit and stop.
