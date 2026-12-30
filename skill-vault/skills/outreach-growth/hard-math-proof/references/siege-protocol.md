# Optional multi-agent mode (siege)

For a problem that single-session staged work did not settle, and only when the user has agreed to the cost. A run is hours long and can use well over a hundred subagent runs (up to 14 rounds, up to 10 workers per round in later rounds). Quota is consumed; no third-party spend. Set a round cap and a stop criterion with the user before starting, and report progress per round.

The main session is the orchestrator: it does no mathematics and does not judge it. It launches fresh subagents and keeps files in order.

## Roles

- Judge (one fresh subagent per step): reads the run files, writes the round summary, appends ledger lines, composes the next round's queries (or concludes), and later writes and finalizes `proof.md`. It may run short Python checks.
- Worker (one fresh subagent per query, in parallel): sees only its query file and the problem statement, never the summary or other answers. Writes its answer to a file as it reasons and ends the file with an end marker line so a finished answer can be told from a cut-off one.

Each query must be self-contained: any prior result it builds on is spliced in inline from the answer file (copy, never retype or paraphrase). Never copy the problem statement into a query; workers get it separately.

## Round loop (cap about 4 queries per round early, up to 10 deeper rounds)

1. Plan (judge): screen the previous round's answers (genuine attempt, or degenerate: refusal, empty, off-topic); rewrite the summary from scratch (established with source, promising partials, dead ends with the refuted statement, open gaps, where to concentrate next); append new ledger lines; write queries. At least half of the queries must attempt open questions the run itself flagged, marked `kind: attempt`; early rounds explore, later rounds exploit.
2. Wave: launch one worker per query file in one message; wait for all to return. Check which answer files carry the end marker; a cut-off file is set aside as partial (leads only, nothing established) and its query is re-run once with the partial handed to the new worker.
3. Audit: when an answer holds a complete written proof of the goal, send two independent verify queries carrying that exact chain; two passes certify it (see `ledger-and-goal.md`).
4. Conclude when the ledger holds the goal settled with two audits, or raise the goal, or the round cap is reached. Before a minimum number of rounds (about 4) conclude only on an audited chain.

## Escalation (from round 4 on, while no complete proof is in hand)

State the single missing statement of the chain in full and send several identical copies of one task asking for a complete proof or an explicit counterexample. Independent attempts at one well-posed statement beat one attempt each at several statements. Remaining queries attack the same statement by a named new approach, a continuation of a partial result, the hardest single step cut out as its own claim, or the one obstruction raised so far. At most two queries may go to other routes. In the first round a missing statement is posed, one query tries to refute it by construction.

## Proof tail

1. Draft `proof.md` (judge), strongest route first, all proved reductions and special cases in full, gaps marked.
2. Refine (twice): re-derive the weakest steps as a hostile referee, check computations with Python.
3. Commit wave: one query per concrete route ("write the full rigorous proof") plus one verify query on the draft, step by step.
4. Finalize: assemble the final `proof.md` with a Status section; run the stand-alone grep from `proof-document.md`. If the goal was already certified twice during the rounds, skip refine and the route queries and run only the verify query.

## Bookkeeping that should not depend on a model

Keep a small state file (settings, current phase, one line per step) so a stopped run resumes where it stopped, never redoing a step whose output exists. Decide mechanically, with a script or plain file checks: which answer files are finished (end marker present), the ledger numbering, and whether the early-conclusion gate is satisfied (goal settled plus two audit lines citing it).

## Safety

Subagents write only inside the run directory. Judge shell use is limited to short Python checks, file copies and concatenation. No web access is needed; results cited from the literature are quoted from memory and flagged. Do not run this mode with permission checks disabled outside a disposable environment.
