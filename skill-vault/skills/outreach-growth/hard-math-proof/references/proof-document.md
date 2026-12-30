# proof.md: structure and checklist

The reader is a referee who sees only this file. Everything the argument relies on is written out in it.

## Structure

1. Problem statement, verbatim.
2. Result: the theorem or the answer, exactly as proved. If only part of the problem is settled, say which part here.
3. Notation and standing definitions.
4. Lemmas, each with a complete proof, in dependency order. Cited standard theorems: precise statement, hypotheses verified at the point of use, and "quoted from memory" where no source was checked.
5. Proof of the main result from the lemmas.
6. Computations: what was checked numerically or symbolically, the command or method, and the output that matters.
7. Status: plain answer to "is the main claim fully proved". Then a bullet list of every remaining gap, each with the exact statement missing. If the goal was raised and not reached, name the proved goal as the main claim and report the raised goal as attempted.
8. Other routes: reductions, special cases and approaches worth recording, with what each established. A proved reduction or special case that bears on the goal belongs in the body, written in full, most general first, not only here.

## Checklist before finishing

- Self-contained: no mention of notes, ledger, scratch or any other file; `grep -nE 'notes|ledger|scratch|answer\.md|r[0-9]+_q[0-9]+' proof.md` is empty.
- Every "clearly", "it follows", "by symmetry" and "similarly" has been unpacked or justified once.
- Quantifiers, edge cases (empty set, n = 0 or 1, degenerate parameters) and the direction of every inequality checked.
- Interchanges of limits, sums and integrals justified; existence and uniqueness claims not assumed.
- The theorem proved equals the theorem stated; no extra hypothesis slipped in.
- Gaps are marked as gaps in the text where they occur and again in Status.

Reply to the user briefly: where `proof.md` is, and whether it resolves the problem completely or, in its own words, what it leaves open.
