---
# am-template: task-map@1 needs=task_map.rows
---
# Task map: which tool for which job
Find the job's area below and use its tools in order; when several areas apply, combine them. No match: choose by skill descriptions.
If the right tool is off in this workspace, say so in one line, name where it is available, and continue with the best tool at hand.
Router suggestions are a candidate list, not a limit; for the same capability, an installed tool named in this map comes before the suggestion. Combine methods that fit; multi-step work runs as a workflow step.
Approval gates, isolated directories, unattended-run limits and the budget come before every suggestion.
Areas: {{?task_map.areas}}

{{#each task_map.rows}}- **{{.domain}}**: {{.chain|arrow}}{{.gate|gate}}{{/each}}
