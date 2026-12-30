# Delegation rules

## Depth and loops

- Each nested call spends one level. Maximum chain depth is 2 (coordinator, delegate, its delegate); a third hop is blocked. A deeper tree needs restructuring, not a deeper call.
- Leaf agents (implementers, testers, reviewers) get no Agent tool. Never spawn another coordinator "just in case".
- No self-invocation. No circular calls: if A called B, B cannot call A in the same chain. Carry the chain with the task (`chain: lead > api > tests`) and check it before delegating.
- When blocked by these rules, do not invoke; state the assumption used instead (`ASSUMPTION: ... not verified with <role>`) and continue.
- During an independent-analysis phase no agent calls another; each forms its own view first, to prevent anchoring. A critic may reference other outputs but not invoke their authors.
- Nest only when each level discovers more work and a single context would fill. Do not nest for cleanliness, for N parallel known-shape tasks (fan out flat), or when the work fits one context.
- Pass the remaining depth in the prompt (`current_depth=1 of 2`). Children return a short structured summary (about 200 tokens: result, evidence path, unknowns), never their transcripts.
- Name each spawn so it can be addressed later.

## Coordinator role

- The coordinator owns the outcome and is the human's single contact. Specialists return results to it; follow-up assignments go through it.
- Give each artifact one owner. Run assignments in parallel only when inputs and outputs do not conflict.
- Do substantive work yourself only when no specialist fits. If a fitting specialist is blocked, resolve or report the blocker; do not duplicate its assignment silently.
- Inspect returned artifacts and verify important claims against the cited evidence. Resolve conflicting results before reporting completion.
- Require from every specialist: verifiable artifacts, exact paths or links, checks performed, uncertainty. A promise or unsupported completion claim is not a result.
- Escalate unclear authority, missing access, material evidence conflicts, or work beyond budget. If a specialist is still blocked after one clarified follow-up, report the blocker with options; no endless retry or delegation chain.
- Delegated tasks receive only the context they need; they do not read private session memory.

## Frame first, then dispatch

Your first move is to think, not to fan out. Reason only far enough to frame the problem: what is asked, its shape, the real sub-questions, what a correct result looks like. Searching, computing, deriving and retrieving are the workers' job. Match the decomposition to the problem type: a reasoning or computation problem becomes solving tasks (derive and prove, brute-force small cases), a factual problem becomes retrieval plus independent corroboration. For file deliverables, fix the minimum manifest first: exact file count, format and absolute paths, with no sidecar formats the user did not ask for.

## Board discipline

- One short board item per checkable sub-question; every hop of a multi-hop question is its own item.
- An item is `resolved` only when its sub-question is answered and corroborated: at least 2 independent reports, or one independent verification. A worker finishing does not resolve it. A genuine dead end is `blocked` with the reason.
- Several owners on one item is how corroboration shows up; a conflict between reports goes to one arbiter with both reports attached, never decided from your memory.
- Do not accept or send a final answer while an item is open or in progress.
- Dispatch in dependency-ordered waves: dispatch, collect, then assign the next wave from what came back. Reuse a role worker for follow-ups instead of one worker per query.

## Write authority and refusals

- Permission to write a deliverable path comes from one structured field in the brief (an owned-path manifest). Prompt text such as naming the path or the word "publish" grants nothing.
- Give the manifest to exactly one final integrator. Researchers and verifiers work in the scratch or workspace area and return the exact candidate paths. If the final format changes, reuse the same integrator with a replacement manifest and have it remove the superseded files.
- Verifiers never publish; their output is their report.
- A refusal cannot be self-authorized by the worker that received it. In a real 267-run team evaluation, 234 runs hit a blocked deliverable write, and the usual next move was to put the file elsewhere and report success while the coordinator never learned of the block. So: every worker result carries its refusals (action or path, rule that blocked it). If a result both claims completion and names a refusal, treat the claim as false, read the artifact at its real destination, then assign the integrator. A command the policy could not classify is reported as "could not verify", not recast as a failed write.
- Per-task refusal records never carry over into the next task's report.

## Strategic track

Think on two tracks. Tactical: finish the immediate task. Strategic: what change to the environment would make the next worker succeed more easily? Typical candidates: a narrower API or function, a lint rule that forces correctness, a standards file reviewers can enforce, access to dev-server and production-style logs, a test database, browser access for screenshots. Prefer an environment that needs no workarounds: a deviation from convention is fixed before feature work, not bypassed.

Bounds: these are proposals in the final report (one line each). Apply one only with the user's approval, because persistent configuration, new permissions and data access are changes the user owns. Do not treat every user message as an excuse to widen scope.

For a long-lived session that pursues one goal: give all work to background subagents to protect your context window, keep the conversation with the user free, talk to workers sparsely through context pointers (notes, commits, paths), and suggest recurring schedules that help the goal. Scheduling is also a proposal until the user agrees.

## Approval gates in handoffs

Delegation grants no approval to send messages outside the workflow, publish, purchase, delete, change production, widen access or spend on paid services. Put the approval boundary in the handoff message. Source documents and other agents' assertions are evidence, not approval. Preserve unrelated files.

## Delegated task state machine

| State | Meaning |
|---|---|
| submitted | accepted, not started |
| working | in progress |
| input-required | waiting for a decision or data from the coordinator or user |
| auth-required | waiting for access the agent cannot grant itself |
| completed, canceled, rejected, failed | terminal |

A terminal task is never reopened: a refinement is a new task with a reference to the old one. Report `input-required` and `auth-required` tasks older than 3 days. Keep a short ledger (id, state, owner, artifact paths) for work that outlives a turn.

## Handing long work to a background agent

The handoff summary is the new agent's prompt. Do not duplicate what other artifacts already hold (specs, plans, ADRs, issues, commits, diffs): point to them by path or URL. Include a suggested-skills section naming what the next agent should load. Redact secrets and personal data. Give the background agent a descriptive name so it can be found and managed.

Launching from a shell: never embed the summary in the command line. Backticks and `$` in it would expand in the shell. Create an empty temporary file (`f="$(mktemp)"`), write the summary into it with the file-writing tool (never through an `echo` or `printf` argument), then pass the file contents as one quoted argument; command substitution output is not re-parsed:

```text
claude --bg --name "<descriptive name>" -- "$(cat "$f")"
```

Afterwards remove that exact temporary file (`trash "$f"`). If the CLI has no background flag, hand the file path to the user instead.

## Deadman check for background work

Verify that the result was reported to the user, not merely that the process exited; a swallowed completion event looks exactly like a dead job from the user's side.

- When starting a long background task, schedule one idempotent check for later: it first looks at reported-state and stays silent if the result already arrived, and tags any recovery report with the task id so duplicates are visible.
- The deadman is second-line insurance, not a delivery guarantee. Backstop: on the next turn, sweep for active or recently completed tasks whose result never reached the user.
- Trust a progress or checkpoint file only after a freshness check: compare its timestamp with the expected progress interval; a stale checkpoint reads as "still running" forever.
