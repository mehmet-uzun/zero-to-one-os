# Nielsen's 10 heuristics: check questions

Mark each as pass, warn, fail or N/A (with a reason). Cite as H1 to H10.

| # | Heuristic | Check |
|---|---|---|
| H1 | Visibility of system status | Loading states shown? Action confirmed? Position in a multi-step process clear? Progress indicators where waits exceed about one second? |
| H2 | Match with the real world | Vocabulary matches users' words? Icons obvious or cryptic? Order natural and logical? Metaphors consistent and accurate? |
| H3 | User control and freedom | Undo, cancel mid-process, always a way back? Destructive actions reversible or confirmed? Is there an emergency exit from every state? |
| H4 | Consistency and standards | Same action, same name everywhere? Similar elements behave alike? Platform conventions followed? Patterns repeat across screens? |
| H5 | Error prevention | Inputs constrained to valid values? Dangerous actions guarded? Error-prone conditions removed? Safe, sensible defaults? |
| H6 | Recognition over recall | Options visible instead of remembered? Context kept across screens? Labels clear enough to act without instructions? Relevant information repeated at decision points? |
| H7 | Flexibility and efficiency | Shortcuts for frequent actions? Customisation? Multiple paths to one goal? Serves novice and expert? |
| H8 | Aesthetic and minimalist design | Every element earns its place? Visual hierarchy clear? Secondary actions subordinate? Information density fits the context? |
| H9 | Recognise, diagnose, recover from errors | Message says what happened, in plain language (no codes), and what to do next? Shown near the source? |
| H10 | Help and documentation | Contextual help where tasks are complex? Help searchable and task-oriented? First run self-explanatory? Answers reachable without leaving context? |

## Severity examples

- Critical: delete with no undo or confirmation; user cannot tell where they are; primary task cannot be completed.
- Major: filter state resets on every page load; error message gives a code and no next step; four setup steps before any value.
- Minor: slightly unclear label; inconsistent capitalisation; secondary action styled like the primary one.

## Usability angle versus accessibility angle

"Low contrast makes the error message easy to miss" is a usability finding. "Contrast is 3.2:1" is an accessibility finding: send it to `wcag-a11y-auditor`.
