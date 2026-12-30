# Claim ledger, goal and audit rule

## Ledger format

Append-only list at the end of `notes.md`, numbered in file order:

```
1. OPEN: [GOAL] <the claim exactly as posed> (plan)
2. PROVED: <lemma statement> (notes section or file where proved)
3. REFUTED: <precise statement> (counterexample or argument)
4. RETRACT 2: <why entry 2 no longer stands>
5. PROVED: [GOAL] <claim> (chain: entries 2, 6, 7)
6. PROVED: [AUDIT] independent check of entry 5 passed (who or which pass, date)
```

- One sentence per line; the ledger is carried into every later step, so keep it short.
- The newest line for a claim supersedes older ones. Remove a claim from force only by an explicit `RETRACT n`.
- A refuted statement is recorded with the precise statement and what refuted it. "Tried and failed" is not a refutation: list it as "set aside, not refuted" in the notes.

## Goal rules

- If the problem fixes the claim, the whole claim as posed, all parts, is the goal.
- If the task is open-ended (improve, extend, find a result), choose one precise statement you judge attainable and tag it `[GOAL]`, OPEN until settled.
- Replace the goal only if it is false, ill-posed, already known, or narrower than the posed claim.
- Raise the goal after it is PROVED only if a clearly stronger result looks within reach; keep the proved goal and its audits in force as the fallback. If the raised goal does not move within two attempts, come back to the proved one and conclude.
- Never present as PROVED a claim stronger than what the argument shows. A raise is always written OPEN first.

## Chain and missing statement

When no complete proof is in hand, keep a section in the notes headed `Chain and missing statement`:

- Chain: the derivation of the goal from PROVED entries (cited by number) plus exactly one unproved statement.
- Missing statement: that one statement written in full, with every quantifier, definition and the hypotheses of the problem it may use. A statement whose proof would leave some admissible objects unsettled is a special case, not the missing statement.
- Why it should hold: a sketch of at most fifteen lines.
- Tried so far: one line per attempt and what it yielded.
- Progress test: counts as progress only a proof of the missing statement or goal, a new PROVED result for all admissible objects that shortens the chain, or replacing the missing statement by a strictly simpler one. Narrowing to a special case or an equivalent rewording is not progress; if two attempts show none, change the mechanism or the decomposition, not the breadth.

## Audit rule

When a complete written chain for the goal exists:

1. Assemble it verbatim into one file (copy, do not retype) and ask an independent checker, who sees only the statement and this chain, to verify every inference and end with an explicit verdict on whether the chain proves the claim exactly as stated.
2. Record each passing check as `PROVED: [AUDIT] ...` citing the goal entry by number.
3. Two independent passing checks certify the goal. If a check finds a gap, RETRACT the PROVED goal line, repair or mark the gap, and audit again.
4. Do not spend checks on results that do not complete the goal chain; do not ask a checker to recall a literature proof from memory.
