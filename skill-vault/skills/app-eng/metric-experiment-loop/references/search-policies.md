# Search policies and the decision ledger

The loop is a search; the policy decides what to try next. The greedy sequential loop is the default. Choose a different operator or policy when it stalls.

## Operators (each is a separate sub-agent prompt)

| Operator | Input | Output |
|---|---|---|
| draft | contract, no solution yet | a new first solution |
| improve | current best plus results history | one targeted change |
| debug | a crashed candidate plus its log | the same idea, repaired |
| analyze | results history | which changes helped, which did not, next hypotheses |
| crossover | two kept candidates | a combination of their best parts |

## Greedy policy parameters (pass as arguments)

| Parameter | Meaning | Default |
|---|---|---|
| `num_drafts` | independent first solutions before refining | 1 (3-5 in race mode) |
| `debug_prob` | chance to debug a crash instead of abandoning it | 0.5 |
| `max_debug_depth` | repair attempts per crashed idea | 2 |
| `max_iterations` | total experiments | 30 |
| `min_delta` | smallest improvement that counts | above measured noise |

Alternatives when greedy plateaus: tree search (expand the most promising branch, with exploration of less-visited ones) or an evolutionary population (keep K kept candidates, apply crossover and mutation). Both need the same locked evaluator and caps; neither changes the hard rules. For a long run, turn the policy into a Workflow script (workflow-script-authoring) so the loop survives context limits.

## Decision ledger

For runs where results feed a decision (promote a config, change a default), keep an append-only JSONL ledger with: id, timestamp, prior accepted winner, fresh information, search size, trial count, top candidates, mark (accept, watch, reject, needs replay), coherence with the prior ledger, promotion-gate result. Downgrade a mark when the data is stale, the replay fails or the metric drifts. Summary lines lead with the decision: "prior winner holds, margin shrank 17%, status watch, next gate: replay on fresh data".

Promotion to anything live (production config, deploy, spend) is a separate gate: repeated confidence from the loop is not approval. Default to dry run or preview; promote only when the candidate beats the prior winner on the chosen metric, correctness and replay checks pass, limits are explicit, evidence is stored, and the user approved the live step.
