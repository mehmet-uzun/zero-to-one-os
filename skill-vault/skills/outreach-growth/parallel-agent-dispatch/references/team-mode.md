# Team mode (optional, experimental)

Use only when the host exposes agent-team tools (team create and delete, task create, list, get, update, send message). If any is missing, use plain parallel subagents; nothing in the main skill depends on teams. Prefer teams over subagents only for a handful of long-running peers that must exchange results, not for fan-out.

## Lifecycle

1. **Compose.** 2 to 5 teammates; smaller teams with clearer ownership win. Read-only roles (reviewers, researchers) get read-only agent types. Spawn names must be unique; if a name was suffixed to avoid a collision, use the suffixed name everywhere.
2. **Spawn.** Create the team, then spawn teammates. Address teammates by their spawn name, never by id or role alias. Discover members from the team config if needed.
3. **Assign.** Create tasks with the brief template (owned files, contract, acceptance criteria), add blocked-by edges, assign owners.
4. **Monitor.** Check the task list at milestones, not every step. Status goes in task updates, never in structured JSON chat messages.
5. **Collect and synthesize.** Merge results with attribution to the source teammate; resolve conflicts with the merge rules in `task-brief.md`.
6. **Shut down.** Send a shutdown request to each teammate and wait for its answer. A teammate that is still working may refuse: wait for its current task, then retry; never force-terminate one with unsaved work. After all have exited, delete the team.

## Communication

- Default: a direct message to one teammate (task notices, questions, "your interface is ready").
- Broadcast only for critical, team-wide changes such as a changed shared contract; each broadcast costs one message per teammate.
- Anti-patterns: routine broadcasts, JSON status messages (use task updates), no message at an integration point, micromanaging, ids instead of names, ignoring idle teammates (assign work or shut them down).
- Plan approval: a teammate spawned with a required-plan mode explores read-only, submits its plan, and works only after the lead approves; a rejection carries concrete feedback.
- Shared files: the lead applies changes sequentially; teammates request them.
- Teammates with a restricted tool list must have the messaging and task tools listed explicitly.

## Troubleshooting

| Symptom | Fix |
|---|---|
| teammate does not answer | check its task status; it may be mid-operation or idle awaiting work |
| teammate cannot see the messaging tool | list the tool in its allowed tools |
| lead broadcasts every status | switch to direct messages and task updates |
| shutdown rejected | wait for the task to finish, then retry |
| two teammates wait on each other | send one a stub or partial result |
