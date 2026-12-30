---
name: plan-grilling
description: "Interrogate an existing plan, decision or design in question rounds until shared understanding: grill me, find blind spots, build a questionnaire. Beni sorgula, planımı didik didik et, kör noktalarımı bul, anket hazırla."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Plan Grilling

Model a plan as a design tree and interview the user in rounds until every branch is settled. Facts are found by you; decisions are asked of the user. Nothing is acted on until the user confirms shared understanding.

## When to use

- The user wants a plan, decision or design stress-tested: "grill me", "interview me about this plan", "find my blind spots".
- A plan has vague or unresolved decisions before it is committed to.
- Optional modes: document-anchored grilling when the repo has a glossary or ADRs; questionnaire mode when the user cannot answer a decision and someone else must.

## When not to use

- No plan exists yet and the idea needs shaping into a design: use brainstorm-to-design.
- The user wants a go / no-go verdict or a red-team attack: this skill only reaches shared understanding, it does not judge.
- Questions a quick search would answer: search first.
- Pure Socratic questioning with no recommended answers, where the user wants to think it through alone: the `rubber-duck` agent.

## Steps

1. **Read the plan** and map it as a design tree. Every decision branches into the decisions that hang off it.
2. **Compute the frontier**: every decision whose prerequisites are already settled. These are the questions you can ask now without guessing at answers you have not heard.
3. **Pre-filter each question**: "would grep, Read or running something answer this?" If yes, do not ask. Delegate facts that need exploration to a subagent and do not block on it: only questions downstream of that fact wait, ask the rest of the frontier now. Aim for at least 30% of candidate questions to be resolved from code or docs.
4. **Ask the whole frontier in one round**, numbered, each with your recommended answer and a one-line reason (use the question tool when available, at most 4 questions per call; split bigger frontiers into consecutive rounds):

   ```
   Q1 - <title>: <question, options if useful>
   Recommended: <answer> because <reason>
   ```
   A question that depends on another open question in the same round belongs to a later round.
5. **Use the six patterns** to cover the tree: intent ("why X and not Y?"), choice ("which side, and what is the deciding constraint?"), open decision ("what blocks it, and when does the blocker resolve?"), trade-off ("which side do you optimize, what is the kill criterion?"), dependency ("is the upstream decision locked?"), uncertainty ("even at 60% confidence, what is your best guess?"). Do not accept "I don't know" as final: offer options with trade-offs and a recommendation.
6. **Recompute** after each answer: settled decisions push the frontier outward and unblock dependent questions. Repeat from step 2.
7. **Stop** when any of these holds: every branch is answered; 3 rounds produced no new questions; the user is tired; or after about 15 questions returns are diminishing. Then write the closing summary:
   - Locked decisions, each with the reason.
   - Open items and what is explicitly out of scope.
   - A re-grill trigger: the event that would invalidate these decisions.
8. **Confirm** shared understanding ("aligned, or adjust anything?"). Do not start implementing before the user says yes.

## Mode: document-anchored

Use when the repo has (or should get) a domain glossary (`CONTEXT.md` or `GLOSSARY.md`) and decision records (`docs/adr/`). Ask which glossary filename the repo uses; do not assume.

1. Open with the pre-flight; findings seed the first questions:
   ```
   python3 <skill-dir>/scripts/context_md_linter.py <glossary-file>
   python3 <skill-dir>/scripts/adr_scanner.py docs/adr/
   python3 <skill-dir>/scripts/glossary_code_consistency.py --context <glossary-file> --code src/
   ```
2. Anchor every question: `anchor: glossary section | ADR-nnnn | code:file:line | plan:line`.
3. Challenge terms: conflict with the glossary ("the glossary defines X as A, you mean B: which?"), undefined term, overloaded term. Cross-check claims against code and surface contradictions.
4. Write a resolved term into the glossary immediately, never batched. The glossary holds no implementation detail. Format: [references/glossary-format.md](references/glossary-format.md).
5. Offer an ADR only if all three hold: hard to reverse, surprising without context, a real trade-off. Format: [references/adr-format.md](references/adr-format.md). Writing it belongs to the architecture-records component if present; otherwise write the short ADR yourself after the user agrees.
6. Close only when the linters are clean after your edits and no new fuzzy terms surfaced in the last 3 rounds.

## Mode: questionnaire for a third party

Use when the user cannot answer a decision and someone else holds the knowledge. Answer only from the environment first (code, docs, web); use this mode only for what remains.

1. Grill the send, not the subject. Ask the user, in one exchange each: who the recipient is (role, expertise, relationship), and what exactly must come back (the decisions or facts the user needs).
2. Write a Markdown file `questionnaire-<slug>.md` in the current directory and report its absolute path. Order: most important question first. One idea per question, never compound, with an answer stub (`>`) under it, and a one-line "why this matters" only where a question could be misread.

   ```markdown
   # <Title>
   **Purpose:** <decision riding on this>
   **From:** <user>  **To:** <recipient>  **How answers will be used:** <where they go>
   ## Context
   <one paragraph for someone who was not in the room>
   ## How to answer
   <deadline, effort; partial answers and "I don't know" are useful>
   ## <Theme>
   ### <One question>
   _Why this matters: <one line>_
   >
   ## Anything else?
   ```
3. Verify every item the user named is covered by at least one question.

## Requirements

Core mode needs nothing. Document-anchored mode needs `python3` (stdlib only). Test the scripts with the built-in samples: `python3 scripts/context_md_linter.py --sample`, `python3 scripts/adr_scanner.py --sample`, `python3 scripts/glossary_code_consistency.py --sample`.

## Verification

- Every question in a round had all its prerequisites settled.
- Each question carried a recommended answer.
- Facts came from code or docs, not from the user.
- The frontier was empty (no branch silently defaulted) before the summary.
- The summary lists locked, open and out-of-scope items plus a re-grill trigger, and the user confirmed alignment.
- Document-anchored: linters re-run clean after edits. Questionnaire: file exists and covers every requested item.

## Pitfalls

- Asking dependent questions early: a guess with a question mark.
- Asking the user for facts that exist in the repo.
- Writing code during the interrogation.
- Being agreeable: if everything looks fine, look harder, then say what you checked.
- Questionnaire mode used for things the environment could answer.
