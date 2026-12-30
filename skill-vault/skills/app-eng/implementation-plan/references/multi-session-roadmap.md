# Multi-session roadmap

Use when the objective spans several PRs or sessions and context loss between sessions would cause rework, or when parallel agents will execute steps. Not for work that fits one PR or fewer than about three tool calls.

## Pipeline

1. **Research.** Check whether git and a remote or tracker are available (if not, use direct mode: edit in place, no branches, no PRs). Read project structure, existing plans and notes.
2. **Design.** Split the objective into one-PR-sized steps (typically 3-12). For each step set: dependency edges, parallel or serial, the model tier needed (strongest for interface or architecture design, default for implementation), and the rollback strategy. Phase large work as mergeable increments.
3. **Draft.** Write one markdown file (default `docs/plans/<project>-<objective>.md`). Every step is self-contained so a cold agent can run it without reading earlier steps.
4. **Review.** Have a fresh, strongest-model subagent review the draft adversarially against the checklist below; fix every critical finding.
5. **Register.** Save the plan, report step count and parallelism, and ask for approval before execution.

## Step shape

```markdown
### Step N: <name>
Depends on: <step numbers or none>     Parallel with: <step numbers or none>
Context brief: <everything a cold agent needs: goal, relevant files and decisions so far, invariants>
Tasks: <checkbox list with file paths>
Verification: <commands and expected output>
Exit criteria: <checkable conditions>
Rollback: <how to undo this step>
```

Invariants verified after every step (for example "all existing tests pass", "no provider imports in core") go in a plan-level list.

## Dependency graph and parallel detection

Draw sequence and dependencies as a flow (steps as nodes, edges as blockers); never a Gantt chart or any duration. Two steps are parallel only when they share no files and neither consumes the other's output. The first phase is a pilot; the plan is a hypothesis, and what the pilot surfaces is expected to revise it.

## Map-style planning for fog

When the way to the destination is not yet visible, keep the roadmap as an index, not a store:

- **Destination:** what reaching the end looks like (a spec, a decision, a change). Name it first; it fixes the scope.
- **Decisions so far:** one line per resolved decision with a link to where its detail lives. A decision lives in exactly one place.
- **Not yet specified:** in-scope questions you cannot yet phrase sharply. Ticket when you can state the question precisely, even if you cannot answer it; fog when you cannot. Do not pre-slice fog into ticket-sized pieces.
- **Out of scope:** work ruled beyond the destination, with a one-line reason. It never graduates back.
- Each decision ticket is sized to one session and resolves one question. Refer to items by name in narration, not by bare ids.
- A session claims exactly one ticket before any work (assign it to itself) so concurrent sessions skip it; never resolve more than one decision ticket per session (research tickets excepted). An open, unassigned ticket is unclaimed; the frontier is the open, unblocked, unclaimed tickets.
- Resolving a ticket clears fog: record the answer, add the gist to Decisions so far, graduate whatever is now specifiable into new tickets, update or delete tickets the decision invalidated.
- A plan-first map produces decisions, not deliverables; the pull to just do the work usually signals the edge of the map.

## Plan mutation protocol

Steps change during execution only through these moves, each with a one-line audit entry (date, move, reason):

| Move | Rule |
|---|---|
| Split | Replace one step by two or more; re-wire edges; keep ids stable by suffixing (`4a`, `4b`) |
| Insert | Add a step; state which edges it joins |
| Skip | Mark skipped with a reason; confirm no dependent needs its output |
| Reorder | Only if no dependency edge is violated |
| Abandon | Stop the plan or a branch; record why and what remains |

Never silently drop a step or reword exit criteria; propose the change and wait for the approver.

## Review checklist (for the adversarial reviewer)

- Every step runs from its brief alone, with exact paths and commands.
- Dependency edges are real and none is missing; parallel pairs share no files.
- Each step has verification commands and checkable exit criteria, and a rollback.
- No step is larger than one PR; no step needs another step's unstated decision.
- Invariants are verified after steps; risky steps are early, cheap checks come first.
- No invented APIs, no time estimates, no deploy steps hidden in code steps.
