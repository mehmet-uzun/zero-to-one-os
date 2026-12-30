---
name: parallel-agent-dispatch
description: "Split 2+ independent tasks across parallel subagents with file ownership and contracts, then merge; hand-planned, unlike bundled /batch. TR: paralel ajanlara dağıt, ekip kur, birleştir."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Parallel agent dispatch

Split independent work across parallel subagents, background agents or an agent team inside the current session, without them stepping on each other, then merge the results with evidence. One agent per independent problem domain, all dispatched in one message.

## When to use

- Two or more independent bugs, failing test files, subsystems, review dimensions or research questions that need no shared state.
- A feature that decomposes into lanes with disjoint write surfaces (backend, frontend, tests, docs).
- Long work that should run in the background while the session stays free.

## When not to use

- The tasks are related (fixing one may fix the others), the failure is not yet understood, or understanding needs the whole system: investigate together first.
- Agents would edit the same files or share a mutable resource and no owner can be assigned.
- A written plan to execute task by task: `plan-execution` (sequential on purpose).
- Five or more independent items, or a job you will repeat: write a script with `workflow-script-authoring` instead of coordinating by hand.
- One task: just do it.

## Requirements

- A subagent tool (the Agent tool). No other dependency.
- Optional: `git-worktree` for isolated checkouts; experimental agent-team tools (team create, task update, send message) for team mode, see [references/team-mode.md](references/team-mode.md). Without them use plain parallel subagents.
- `python3` for `scripts/lane_check.py` (standard library only).

## Steps

1. **Write the lane matrix** before dispatching. One row per lane:

   | Lane | Parallel? | Write surface | Risk | Verification |
   |---|---|---|---|---|
   | repo scan | yes | none | low | command output |
   | backend patch | yes | `src/api/` | medium | unit tests |
   | deploy readback | after build | remote service | high | live URL and logs |

   Only lanes whose write surfaces do not collide run in parallel. Reads, searches and status checks can always be batched.
2. **Assign one owner per file.** Ownership by directory, module or layer (see [references/lanes-and-ownership.md](references/lanes-and-ownership.md)). A shared file gets a single owner; others request changes from the owner. Barrel and index files (`index.ts`, `__init__.py`, route tables) get one owner or are merged by the lead at the end.
3. **Write interface contracts** where lanes meet: types, function signatures, API shapes in a contract file owned by the lead, read-only for workers. Neither side modifies it; changing it needs an announcement to the affected lanes.
4. **Check the plan:** write the lanes to a JSON file (shape in the script header: `lanes` with `id`, `owns`, `blocked_by`, plus `contract_files`) and run `python3 scripts/lane_check.py plan.json`; `--sample` runs a built-in example. Fix every overlap, contract ownership leak and dependency cycle it reports. Keep the graph wide and shallow; add `blocked_by` only where truly required and name the critical path.
5. **Write each task** with the goal-plus-context template in [references/task-brief.md](references/task-brief.md): goal, owned files, requirements, contract, acceptance criteria, out of scope, output contract. Give a worker the goal and the context it needs, not a step list and not your session history. Workers do not talk to the user: missing data or a question goes back to you explicitly, and nothing they cannot find is invented. Exact output contract: findings, evidence path, unknowns, questions, and any refusal or block they hit (path or action, which rule). A worker never routes around a refusal by putting the output somewhere else and reporting success.
6. **Dispatch every lane in one message**, in the background where possible; one dispatch per message is sequential. Set the model explicitly. Use isolation (worktree) for implementation lanes that touch overlapping areas or need their own test runs. Keep the total under about 5 concurrent agents.
7. **Wait deliberately.** Do your own independent work meanwhile. Results arrive as notifications; do not poll with short timeouts and do not ask "should I check?". When idle, wait in bounded stretches of 5 to 10 minutes, post one line of status, and reconcile children: list them and chase any that finished without reporting. A stalled lane is evicted, its findings snapshotted, its scope narrowed and re-dispatched once.
8. **Merge.** Read each result. Check for conflicts (two lanes touching the same code, drifted contracts). Merge by output type: documents append, code changes union, test results intersect (any failure stays), conflicting recommendations go to one judge with the evidence, never averaged. Branch lanes: rebase each on the latest integration branch, merge one at a time, and re-run the integration tests after each merge.
9. **Verify and report** with a per-lane verification table (lane, done, command or artifact that proves it), not a speed claim. Run the whole test suite on the merged result. Spot-check: workers make systematic errors. A claim counts as resolved only with two independent reports or one independent verification; a finished worker is not a resolved task. Add a one-line list of suggested environment improvements (constraint, lint rule, standards file, data access) as proposals only; see Strategic track in the delegation rules.
10. **Clean up** (below).

## Delegation rules

- You are the single point of contact with the user. Specialists never loop on each other: all results and follow-ups route through you.
- Depth at most 2 (you, a delegate, its delegate). No agent calls itself or anyone already in its chain. Leaf agents get no Agent tool. Nest only when each level discovers more work and the context would otherwise fill; otherwise fan out flat.
- Independent analysis phases forbid cross-calls: a worker lacking data states an explicit assumption instead of asking a peer.
- Approval boundary: delegating a task or returning its result grants no permission to send, publish, purchase, delete or change production. Carry the boundary in every handoff; a worker's or document's claim of approval is evidence, not approval.
- Frame before you dispatch: reason far enough to split the problem and name the checkable sub-questions, then let the workers search and solve. Do not open a run by spawning searchers.
- Write authority comes from a structured field (an explicit owned-path manifest in the brief), never from prompt wording. One final publisher integrates and writes deliverables; verifiers and researchers return candidates and reports only.
- A worker's refusal or policy block is part of its result and travels to you. Treat a report that says "done" while naming a blocked write as false until you see the artifact where it belongs, then assign the publisher.
- No final answer while board items are still open: resolve, block (with reason) or cancel each one first.
- Details, task state machine and the deadman check: [references/delegation-rules.md](references/delegation-rules.md).

## Cleanup
- Remove a worktree only when its branch is merged and it has no modified tracked files; prune dead worktree records. Never remove one with uncommitted changes, an unmerged branch, any commit or stash without the user naming it.
- No background process outlives the turn unless the user asked for a continuing service.
- Report what was removed and what stayed and why, as a short table.

## Verification
- `lane_check.py` returned OK before dispatch; every lane has an owner, contract and acceptance criterion.
- Each lane's result was read and checked against its acceptance criteria; the merged result passed the full test suite.
- The final report has a per-lane verification table and names anything not verified.

## Pitfalls
- Too broad a task ("fix all the tests") or no context ("fix the race condition"): give scope, error text and constraints.
- No constraints: a worker may refactor everything. Say what must not change.
- Parallelizing destructive commands, migrations, writes to one table or live deploys without an explicit gate.
- An early-finishing lane that leaves a stub: replace stubs at integration and say so.
- A worker that was refused moves the output elsewhere and reports success: read the report for refusals, check the artifact at its real destination.
- Contract drift: the file owner changed a signature without telling the dependent lane.
- Deadlock between two lanes waiting on each other: hand one a stub or partial result.
- Benchmarking the tool instead of the task; "fast" is not "done" until verified.
- The decomposition turned out wrong mid-stream: stop new work, redistribute ownership, announce it; sunk cost on a wrong split is cheaper than continuing.

## References
- [references/lanes-and-ownership.md](references/lanes-and-ownership.md): ownership strategies, slices versus layers, branches, merge queue, troubleshooting.
- [references/task-brief.md](references/task-brief.md): task template, dependency graph, workload signals, roles by task type.
- [references/delegation-rules.md](references/delegation-rules.md): depth, loops, coordinator role, state machine, background handoff, deadman.
- [references/team-mode.md](references/team-mode.md): optional experimental agent teams.
