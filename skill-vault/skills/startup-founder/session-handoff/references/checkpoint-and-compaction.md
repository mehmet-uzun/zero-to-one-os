# Checkpoints and compaction

Whether and when to compact or clear is decided elsewhere (delegation-router, or the user). This file covers what to write down before it happens and how to re-anchor afterwards.

## What survives

| Survives compaction | Lost or reduced to the summary |
|---|---|
| Project and user instruction files (reloaded after compaction) | Reasoning and analysis from earlier turns |
| Files on disk, including checkpoints and plans | Contents of files you read earlier |
| Git state: commits, branches, the working tree | Tool outputs and their exact error messages |
| Hook-injected context that runs again (rules, post-compact note) | Rules and preferences agreed only in conversation |
| The task list, only if the task tools are enabled in this setup | Decisions made early in the conversation |

The task list is not a durable record: it may not exist in the reader's setup. Write the plan to a file before compacting.

## Checkpoint content (at most 50 lines)

- Completed: what was finished, each with its artifact.
- State: branch and head (filled in automatically), uncommitted files, tests with the command that shows their status.
- Open questions.
- Next steps in priority order.
- Active rules: the 3-5 rules agreed in this conversation that live in no file. If one should outlive the session, propose adding it to the project instruction file (context-file-architect).
- Context for next session: paths and one-line pointers, not content.

Save one before switching tasks, before risky operations, before `/compact` or `/clear`, after a failed approach, and at phase boundaries (research to plan, plan to implementation). Mid-implementation is the costly moment to lose context; checkpoint first.

## Re-anchoring after compaction

1. Re-read the project instruction file and the latest checkpoint; do not rely on remembered wording.
2. Restate the active rules, one line each.
3. Check the planned next action against them before running it.
4. Re-read any file before editing it; the summary does not hold its contents.
5. If a prior decision is unclear, read where it was recorded rather than guessing.

The session-lifecycle hook adds a post-compact note with the branch, head and uncommitted files it recorded just before compaction, and says whether a handoff or checkpoint was saved in the preceding 30 minutes.

## Compact instructions block

Suggest this section for the project instruction file (CLAUDE.md or AGENTS.md); the compaction summary follows it. Adding it is a change to the instruction file, so it goes through context-file-architect's approval step.

```markdown
# Compact instructions
Keep: open tasks and their status, decisions with their reasons, changed file paths with line numbers,
function signatures and interfaces in play, exact error messages and whether each is resolved,
pending approvals, running background jobs.
Drop: dead-end debugging steps, repeated tool output, full file contents when only one function mattered,
full stack traces once the root cause is known.
```

## Health signals for long sessions

| Signal | Action |
|---|---|
| Context hint from the hook, or a phase boundary | write a checkpoint |
| Earlier decision contradicted, naming or style drifting | re-read the source of truth, restate the active rules |
| A read returns something unexpected | re-read instead of trusting cached state |
| Scope growing without bound | write a handoff and split the work |

## Writing the compaction summary note

When you are asked to write the summary that replaces the conversation (a custom `/compact` instruction, a compaction prompt, a subagent that summarises), write it as a note to yourself, first person and present tense, in your own train of thought. It must keep:

- The exact commands that were run, the exact paths, whether each succeeded, and the concrete values or error text they returned.
- Decisions already settled, kept apart from questions still open.
- A forward plan: what you will do next and in what order.
- Anything an earlier step claimed was done but never verified, listed under a separate heading and treated as unverified, not as fact.
- The most recent user messages verbatim (size-capped); never paraphrase the latest instruction.
- Any path to spilled or offloaded tool output that appears in the history, so the prose backs up whatever index the harness keeps.

Drop pleasantries, dead-end reasoning and anything an artifact on disk already holds; point to it instead.

## Choosing the summary shape

One shape does not fit every run. Pick by what the conversation mostly did:

| Dominant work | Preserve exactly |
|---|---|
| Coding, files, shell, data computation | commands, paths, returned values, error text, settled vs open, unverified flags |
| Web or document research | candidate entities, ruled-out options with reasons, source URLs, queries already run |
| Mixed or unclear | use the research shape: losing a ruled-out candidate costs more than keeping an empty section |

Ties go to the research shape for that reason. Orchestration and meta calls (planning, tool listing) do not count towards the vote.

## Record the compaction event

If a harness, hook or workflow you control performs compaction, write one record per event to the audit log: turn, tokens before and after, which tier or strategy produced the summary, whether the summary was produced or the step fell back to a deterministic cut, and the summary text itself. Without the summary text the quality of what survived cannot be audited afterwards; only behaviour can. Distinguish "summariser ran and failed" from "nothing to summarise" in the record. In a plain Claude Code session the equivalent is the checkpoint you saved just before: keep it, it is the evidence of what was meant to survive.
