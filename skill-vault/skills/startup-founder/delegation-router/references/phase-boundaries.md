# Phase boundaries

A phase is a chunk of work inside a session: exploration, planning, implementation, QA. It ends when you think "that part is done". The boundary between two phases is the only place the decision below belongs. Mid-phase there is nothing to decide: continue, or split the remaining work into subagents. Compacting mid-phase loses the thread.

## The five options

| Option | What it does |
|---|---|
| Continue | Stay in the session. Costs nothing, loses nothing |
| `/clear` | Empty the window and start from nothing; the old session stays resumable |
| Handoff file | Write a portable file and seed a session anywhere with it (session-handoff skill) |
| Subagent | Send a tightly scoped task to its own window and get a report back |
| `/compact` | Compress this context and carry the summary forward; pass an instruction so the summary keeps what the next phase needs |

## The tree

Work top to bottom at the boundary. The first yes wins.

1. **Can you continue?** Yes if the next phase needs this phase as a primary source (planning into implementation wants the reasoning verbatim, not a summary), or if enough of the window's sharp zone is left for the next phase to fit (roughly the first 150k tokens; adjust to your model). Rule this out first: it is free.
2. **Is everything in this session irrelevant to what comes next?** Exploration, decisions and dead ends are all disposable: `/clear`. Cheapest move on the board. The mistake is one-way: clearing relevant context loses the why behind what was built, and reading the diff back does not return it.
3. **Does something need to travel?** Use a handoff file only for: a new harness or tool, a new directory or repo, another person, or a side task forked off mid-phase. A file buys portability; if nothing travels, skip it.
4. **Can the task run unattended?** Scoped tightly enough to run with nobody steering (an automated review reading a diff and reporting is the standard case): subagent, and leave this session untouched.
5. **Otherwise `/compact`**: relevant context, same harness, same directory, and you stay in the loop. Give it an instruction (`/compact next we QA the checkout flow`).

## Primary and secondary sources

Every move except Continue turns a primary source (the session as it happened) into a secondary one (a summary). Primary: full information, much noise, little room left. Secondary: lossy, less noise, much room. That is why question 1 comes first: pay the loss only when staying costs more than it saves.

## Checks

- The decision is stated with the question number that produced it.
- Anything the next phase needs verbatim (a decision, a constraint, an error message) is either kept by continuing or written into the handoff or compact instruction.
- A handoff file is written only when answer 3 was yes.

These are judgement calls; the same boundary can go two ways on two days. The value is in asking the questions in order, at the boundary.
