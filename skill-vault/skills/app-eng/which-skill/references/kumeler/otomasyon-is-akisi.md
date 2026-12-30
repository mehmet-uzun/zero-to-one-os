# otomasyon-is-akisi

n8n/Zapier tipi iş akışı, zamanlanmış iş, cron

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `ops-report` | workflow (registered) | Weekly operations report from a deterministic collector: irreversible actions without approval evidence, stale approval packages (publish G1, deploy G2), lesson queue, tasks, alerts, budget… | Workflow tool, name `z2o-os:ops-report` or scriptPath `<core>/workflows/ops-report.js` (Claude Code only; elsewhere read the script) |
| `automation-auditor` | agent | Read-only, evidence-based inventory of existing automations: OS cron, scheduled tasks, hooks, CI schedules, workflow engine flows, MCP; flags broken, stale, overlapping, missing… | read and follow `library/otomasyon-is-akisi/automation-auditor/SKILL.md` |
| `cron-expression-check` | skill | Validate and explain a single cron expression: field ranges, plain-English meaning, next run times, daily frequency, timezone, DST and day-of-month vs day-of-week pitfalls. TR: cron ifadesini… | read and follow `library/otomasyon-is-akisi/cron-expression-check/SKILL.md` |
| `low-code-workflow-builder` | skill | Design and build a new n8n workflow: pick a pattern (webhook, HTTP API, database, AI agent, scheduled), configure nodes, {{ }} expressions, Code node JS/Python, validate, build incrementally. TR: n8n… | read and follow `library/otomasyon-is-akisi/low-code-workflow-builder/SKILL.md` |
| `low-code-workflow-ops` | skill | Operate and debug a running n8n instance via n8n-cli: list, export and back up workflows, activate or deactivate, inspect failed executions, draft vs published version, promote between instances via… | read and follow `library/otomasyon-is-akisi/low-code-workflow-ops/SKILL.md` |
| `scheduled-run-gate` | skill | Deterministic pre-gate for every scheduled or headless run, before any context is read: PAUSED switch, local time window, once per period, atomic lease with expiry and resume, skip record, progress… | read and follow `library/otomasyon-is-akisi/scheduled-run-gate/SKILL.md` |
| `source-change-watcher` | skill | Build a poller that reports only new or changed items from a source: RSS/Atom feed, JSON endpoint, repo releases and issues, page snapshot diff, watermark dedupe. TR: kaynağı izle, yeni öğeyi bildir… | read and follow `library/otomasyon-is-akisi/source-change-watcher/SKILL.md` |
| `staged-action-queue` | skill | Stage an automation's side-effecting actions (send, publish, spend, delete, live config) as proposal packets in an approval queue; human approves, apply, read back, measure impact at due date… | read and follow `library/otomasyon-is-akisi/staged-action-queue/SKILL.md` |
