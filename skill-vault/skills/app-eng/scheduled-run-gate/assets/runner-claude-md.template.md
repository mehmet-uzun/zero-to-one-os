# Runner: unattended jobs

This folder is the working directory of scheduled (desktop scheduled task) and headless (`claude -p`) jobs. Profile: unattended. Nobody is there to answer: never attempt an action that needs approval. The workspace instruction file is not loaded in this profile; the paths a job needs are below. Write reports in {{lang_name}}; dates in file names and headings follow {{date_format}}.

## Paths
| Path | Use |
|---|---|
{{path_rows}}

## Rules
- Output is local files only. When an alert is needed, append one line with `python3 {{alerts_py}} append --source <job> --text "<one-line summary>; report: <path>"`; it keeps the alert file's own line form. Never edit existing lines.
- No outbound writes: publish, send, push, deploy, pull request, issue, comment, calendar, share, creating scheduled tasks. When a step needs one, do not do it; leave a line `Approval needed: <step>` in the report.
- No web access (web fetch, web search, crawlers, search services). Mark a step that needs web data as `Run interactively: <step>` in the report. Read-only GET and HEAD requests are allowed only to the hosts in the network allowlist of the runner settings.
- No paid model or API call and no call that sends data to a third party.
- Never read a path inside an isolated directory: {{isolated_list}}.
- Never change configuration (settings, hooks, rules, skills, agents, workflows, instruction files, MCP config, this folder); write proposals into the report.
- Start each report with: run time, sources read, result summary. Mark what could not be checked as `not verified`.

## Jobs
| Job | Schedule | Workflow | Output |
|---|---|---|---|
{{job_rows}}
