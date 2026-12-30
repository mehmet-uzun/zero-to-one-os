---
name: low-code-workflow-ops
description: "Operate and debug a running n8n instance with n8n-cli: list, export, back up and diff workflows, activate, inspect failed executions, draft vs published, promote via Git. TR: n8n hata ayıkla, execution incele, akışı yedekle, terfi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Operate and debug a running n8n instance

Manage a live n8n instance from the command line with the official `n8n-cli`, and debug failing workflows without causing new side effects. Live instances hold real credentials and real data: read first, write only after a backup, and ask before anything irreversible.

## When to use

- Listing, exporting, backing up, updating, activating or deactivating workflows on an existing instance.
- A workflow failed, produced a wrong or empty value, or the user says it still fails.
- Moving projects between instances (for example staging to production) through a Git repository.
- Auditing credentials and nodes on an instance.

## When not to use

- Designing or building a new workflow: use `low-code-workflow-builder`.
- Staging an automation's irreversible actions for human approval: use `staged-action-queue`.
- Editing the n8n product source itself.

## Requirements

- An n8n instance (self-hosted is fine) and an API key with the scopes the commands need.
- `n8n-cli` binary (from the official n8n repository; follow its README for installation) and `jq`.
- Environment variables `N8N_URL` and `N8N_API_KEY`. Prefer them over `n8n-cli login`, which writes the key to a config file.
- Optional for promotion: a Git repository and a deploy key.

## Setup

```bash
export N8N_URL=https://n8n.example.com
export N8N_API_KEY=...            # set it in your shell or secret store, never type it into chat or a command line
n8n-cli workflow list --limit=1   # connectivity check; read-only
```

Global flags: `--json`, `--jq '<filter>'` (implies JSON), `--format table|json|id-only`, `--quiet`, `--no-header`, `--debug` (HTTP details to stderr; may echo headers, keep the log private). Output switches to JSON automatically when piped. Never print or log the API key; when showing configuration, mask it.

## Steps

1. **Read before you write.** Identify the target instance (`n8n-cli config show` with the key masked, or the `N8N_URL` value) and state it. List and get only.
2. **Back up before any update**: `bash scripts/backup-workflows.sh <dir>` exports every workflow to `<dir>/<id>-<name>.json` and writes an index; or one workflow: `n8n-cli workflow get <id> --json > backup.json`. Commit the directory to Git for history.
3. **Diff before applying** an update: `n8n-cli workflow get <id> --json | diff -u backup.json -` or `jq -S` both sides first. Show the diff to the user for non-trivial changes.
4. **Update** with JSON through stdin or file only: `n8n-cli workflow update <id> --file=updated.json`. Never pass JSON bodies or secrets as flags.
5. **Activate or deactivate** (`workflow activate <id>`, `workflow deactivate <id>`) only when the user asked for it; activating starts real triggers.
6. **Debug failures** with the read-first procedure in [references/debugging.md](references/debugging.md): `execution list --workflow=<id> --status=error --limit=10`, then `execution get <id> --include-data`.
7. **Promote between instances** with the commit-pinned procedure in [references/promotion.md](references/promotion.md).
8. **Verify** the result on the instance (see Verification) and report only what you read back.

## Command map

| Area | Commands |
|---|---|
| workflow | `list [--active] [--tag=] [--name=] [--limit=]`, `get`, `create`, `update`, `activate`, `deactivate`, `delete`, `transfer --project=`, `tags` |
| execution | `list [--workflow=] [--status=canceled\|error\|running\|success\|waiting] [--limit=]`, `get [--include-data]`, `retry`, `stop`, `delete` |
| credential | `list`, `get` (metadata only), `schema <type>`, `create`, `delete`, `transfer` |
| project, tag, variable | `list`, `get`, `create`, `update`, `delete`; projects also `members`, `add-member`, `remove-member` |
| data-table | `list`, `get`, `create`, `delete`, `rows`, `add-rows`, `update-rows`, `upsert-rows`, `delete-rows --ids=` |
| other | `audit [--categories=credentials,nodes]`, `source-control pull`, `user list`, `config show` |

Irreversible commands: every `delete`, `execution retry` on a workflow with write nodes (it runs them again), and `source-control pull` over unsaved changes. Ask first, with the target id and name.

Useful compositions:

```bash
n8n-cli workflow list --jq '.[].id'
n8n-cli workflow get <id> --jq '.nodes[].name'
n8n-cli execution list --workflow=<id> --status=error --json
n8n-cli workflow get <id> --json | jq '.name = "New name"' | n8n-cli workflow update <id> --stdin
```

Workflow JSON shape: `{"name", "nodes": [{"name", "type": "n8n-nodes-base.<node>", "position": [x, y], "parameters": {}}], "connections": {"<source name>": {"main": [[{"node": "<target>", "type": "main", "index": 0}]]}}}`. Use `workflow get <id> --json` on the instance for real examples.

## Credentials and secrets

- `credential get` returns metadata, not secrets. Use `credential schema <type>` to learn required fields before creating.
- Create credentials with `--stdin` or `--file`, never `--data='{...}'` on the command line (shell history, process list).
- Do not ask the user to paste secrets into chat. Tell them where to enter the value (the credential dialog in the n8n UI) and for OAuth to copy the redirect URL from that dialog.
- Setup and credential questions: answer only from fetched n8n documentation pages (a web fetch tool or an optional docs MCP) and end with the source page. If the docs cannot be loaded, say so and give only generic UI guidance; do not invent provider-specific steps.
- Run `n8n-cli audit` periodically and report the findings as they are.

## Verification

- After an update: `workflow get <id> --json` and diff against the intended JSON; confirm `active` state matches what was requested.
- After a fix to a live workflow: a new execution of the published version succeeded (see draft vs published in [references/debugging.md](references/debugging.md)); an earlier run proves nothing.
- Backups: the index lists as many files as `workflow list` returned, and each file parses with `jq empty`.
- Anything not read back is reported as "not verified".

## Pitfalls

- Declaring a fix "working" without re-running the failing path.
- Re-running a node or a whole execution that writes (send, create, update, delete, non-GET HTTP): it repeats the effect for real.
- Testing the draft while production runs the older published version.
- Updating a workflow without a backup, or a partial update that drops nodes you did not fetch.
- Putting an API key or credential JSON on a command line, in a log, or in chat.
- Exit code ignored on promotion: codes 3 and 4 import nothing.
- Deleting the workflow, credential or tool that did a job without asking.

## References

- [references/debugging.md](references/debugging.md): read-first debugging, draft vs published, safe vs unsafe re-runs, recovery strategies.
- [references/promotion.md](references/promotion.md): Git-based promotion between instances with commit pinning.
- `scripts/backup-workflows.sh`: export all workflows plus an index.
