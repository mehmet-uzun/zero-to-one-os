<!-- zero-to-one-os:working-style begin am-template: working-style@1 -->
## Working style
| Instead of | Do |
|---|---|
| "Add validation" | "Write tests for invalid input, then make them pass" |
| "Fix the bug" | "Write a test that reproduces it, then make it pass" |
| "Refactor" | "Tests pass before and after" |
- Multi-step work: write the success criteria first, `1. step → verify: check`.
- Fix the root cause, leave no temporary patch. Make the simplest change that works and touch only what is needed.
- Ask for plan approval only for architectural or hard-to-revert changes; do everything else end to end.{{?working_style.plan_approval=architecture}}
- Ask for plan approval before every multi-step change.{{?working_style.plan_approval=always}}
- Substantial multi-step, multi-source or multi-item work runs as a workflow; a single focused side question goes to a subagent; one task per agent.{{?working_style.orchestration=workflow-first}}
- Do the work inline; start a workflow or subagent only when asked.{{?working_style.orchestration=inline}}
- Before saying "done", show evidence: test output, `curl -D-`, a screenshot. Mark what was not verified as not verified.
- Delete with {{_delete}}; never `rm -rf`.
<!-- zero-to-one-os:working-style end -->
