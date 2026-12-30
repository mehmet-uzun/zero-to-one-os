# Executing a delegation

Use this when a handoff is actually going to run, to a subagent or to another provider's CLI. A recommendation alone needs none of it.

## The brief

The delegate does not inherit the conversation. Write a self-contained brief:

1. Goal and why it matters.
2. Requirements and constraints, including what must not change.
3. Files and context it needs, with paths.
4. Expected output (format, location) and how success is checked.
5. For debugging: the reproduction, the evidence and every failed approach.
6. For code inspection: the comparison baseline, and which changes are committed, staged, unstaged or untracked.
7. Permitted actions: read-only, or the exact write scope.

Return format to request: STATUS (DONE, DONE_WITH_CONCERNS, BLOCKED, NEEDS_CONTEXT), then findings or changes, then evidence. When blocked after 3 attempts: STATUS, REASON, ATTEMPTED, RECOMMENDATION.

## Enforcement

- Review and diagnosis are read-only. Enforce it with the delegate's tool or permission restrictions, including external tools that can write. A sentence in the prompt is not enforcement. If the restriction cannot be established, return the prepared brief and say why it was not run.
- Authorized edits get a scoped write permission, existing user changes are preserved, and an isolated worktree is used when concurrent edits would conflict. Never bypass permissions.
- While a delegate edits files, the main agent does not edit them.

## Another provider's CLI (optional)

Preflight, without launching a model task:

1. Run the binary's version and help output; read the provider's non-interactive-mode documentation if flags are unclear.
2. Check which models are listed, whether the account is authenticated, and whether a cheap no-op run works. These are three different facts.
3. Do not change global defaults, install software or switch models silently to make a call succeed.

Run:

- Start from the right project directory, selecting the requested or recommended model explicitly for this call.
- Send the brief through stdin or a file. Never interpolate prompt text into a shell command.
- Use a fresh session, a bounded timeout, and separate stdout and stderr files in a unique temporary directory outside the project.
- Tell the user while a long call runs.

After the run:

- Read the exit status and the whole result. An empty reply, a timeout or a permission failure is a failure, not a success.
- On failure stop and report. No automatic retry, no escalation to a larger model, no second round. If a timed-out process may still be running, settle its status before touching the same files again.
- Weigh the findings against evidence, inspect any edits, run the appropriate checks inside existing authorization.
- Report the outcome, the checks actually run and the remaining uncertainty. State the model requested separately from the model observed; do not invent an observed identity.
- A correction outside the requested scope is recommended, not made.

## Sharing responsibility

A delegate does side research, synthesis or a bounded change. The main agent keeps shared-state writes, integration, the critical-path reasoning and the final answer. Follow-up messages go to the same delegate: send to the existing subagent, or use a deterministic session name for a CLI so the context is reused. Repair and retry once only for a start-up or setup failure, never for a task result.
