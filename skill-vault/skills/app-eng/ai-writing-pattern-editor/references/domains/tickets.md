# Domain: tickets, work orders, bug reports

Covers tasks and bug reports you file (replies belong to `dev-replies.md`). Weight factuality, specificity and templatedness. A tracker's field template is a container, not a tell.

## Human baseline

Imperative, minimal, complete enough that the assignee can start without asking and knows when they are done.

## Tells and fixes

| Tell | Fix |
|---|---|
| Long background before the ask | Only what the assignee does not already know; link the rest |
| Description restating the title | Start where the title stops |
| Obvious steps enumerated ("1. Open the repository") | Only the non-obvious steps and exact commands |
| Vague acceptance: "works correctly", "improved performance" | Testable criteria: the command and the output that means done, as supplied |
| Every template field filled with prose | Empty or "N/A" is a valid value |
| Round scope words: "refactor the module", "clean up" | The boundary: which files or functions are in, which are out |

## Rules

1. Title is the outcome, not the activity ("Retry queue drops jobs on redeploy", not "Investigate queue issue").
2. Bug reports: exact repro (versions, commands, input), expected versus actual with real output, frequency. If it cannot be reproduced, say what was tried.
3. Acceptance criteria are testable or they are not criteria.
4. Link, do not repeat.
5. Priority and estimate stated bare, without justification paragraphs.
