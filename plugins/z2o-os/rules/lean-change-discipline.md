# Lean change discipline

- Read the task and its flow first. State assumptions; if readings differ, ask.
- First rung that holds: needed at all (YAGNI), in codebase, stdlib, platform, installed dependency, one line, minimum code. No unrequested abstraction or dependency.
- Surgical diff: every changed line traces to the request. No neighbor reformatting; match local style. Remove only what you orphaned; report other dead code.
- Bug: reproduce first, grep all callers of what you touch, fix the shared root cause once.
- Plan as "step, verify: check" (validation: invalid-input test first; refactor: green before and after).
- Mark a deliberate shortcut `debt: <ceiling>, upgrade when <trigger>`.
- Comments: default none. Only a constraint the code cannot say (upstream bug, ordering, caller invariant); rationale goes in the commit message.
- Never trim boundary validation, data-loss handling, security, accessibility or anything requested. A refactor hides no behavior change.
- Verify target, scope and approval before destructive, public, production, billing or messaging side effects.
- A recurring failure becomes a test or guard. A skipped command is never reported as passing.
