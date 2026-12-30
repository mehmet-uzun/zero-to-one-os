# Debugging a running n8n instance

Read first, change second. Every command here is read-only unless marked.

## 1. Find the failing run

```bash
n8n-cli execution list --workflow=<id> --status=error --limit=10 --json
n8n-cli execution get <execId> --include-data --json > exec.json     # full node input and output
jq '.data.resultData.error' exec.json                                 # top-level error (shape can vary by version; inspect the JSON)
jq '.data.resultData.runData | keys' exec.json                        # which nodes ran
```

Reached nodes versus the workflow's node list shows where the run stopped: a node missing from `runData` was never reached. Treat an execution error, partial coverage, an empty node or a missing node as a real defect to investigate, not something to explain away.

## 2. When the user says it still fails

Do not say it is fixed, verified or working, and do not blame stale state or a test artifact. Re-run the failing path (manually triggered test or a fresh live execution) and inspect the real result. If you cannot re-run it, say so plainly and name what is unconfirmed.

## 3. Draft versus published

A published workflow runs the version that was published, not the draft you edit. Saving creates a draft; it is not live until published.

- Compare the version each execution ran with the instance's active (published) version when the API exposes version fields (look for ids such as the execution's workflow version and the workflow's active version in `execution get` and `workflow get`). Only a run whose version equals the active version ran the published code. A draft run proves nothing about production.
- If the draft differs from the active version, the latest changes, including your fix, are not live.
- When inviting a retest, say whether it tests the draft or the published version.
- Do not report a fix as live until the published version is the fixed one: ask whether to publish it, and after publishing confirm with a new live run.
- If the API does not expose versions in your instance version, check the version history in the UI and say that you could not verify it from the CLI.

## 4. Safe and unsafe re-runs

A re-run is a real run with real credentials on real data.

| Node kind | Re-run for real? |
|---|---|
| Read (get, getAll, search, list, download, GET request) or pure transform (Set, IF, Filter, Code without network or file access) | Safe |
| Write (create, update, upsert, delete, send, append, non-GET request) | Do not run for real: it sends, charges or deletes again |
| Unsure | Treat as a write |

`n8n-cli execution retry <id>` re-executes the workflow, including write nodes after the failure point; do not use it on a workflow with write nodes without the user's explicit acceptance of a second write.

"It already ran anyway" is valid only for a node that errored outright and changed nothing. A node that partly succeeded before failing (a send that delivered some messages and then hit a rate limit) delivers them again.

For a write node, debug without running it: read the failed execution, inspect the resolved parameters and the incoming items in `exec.json`, and explain the fix. Failures in write nodes are nearly always in their input or parameters, both visible without sending anything. If you truly need a real run, state plainly what it will do to the user's data and let the user choose; a generic approval prompt that only shows a node name is not consent.

Mocked or simulated input shows only that a node handles the data you invented. Report node-level behavior, not workflow behavior, and say "simulated". Invented input does not make a write node safe.

## 5. Successful run, wrong or empty value

Nothing errored but a field is empty or wrong:

1. Open the node's input and output items in `exec.json` for the run.
2. Check the expressions in that node's parameters: most "empty parameter" cases are expressions that resolve silently to null, undefined or an empty string, not thrown errors. Typical causes: webhook payload is under `body`, a node name with spaces needs bracket notation, a field name differs in case.
3. Compare with the upstream node's actual output item shape.
4. Variables, secrets and environment values are not stored in execution data; an expression that references them can look empty when replayed. That is not by itself a bug.

## 6. Recovery strategies

- **Start fresh**: configuration severely broken. Note the required fields, build a minimal valid node, add features one at a time, validate after each.
- **Binary search**: workflow validates but executes wrongly. Disable or remove half of the nodes, test; if it works the problem is in the removed half, otherwise in the remainder; repeat until isolated. Do this on a copy, not on the live workflow.
- **Clean stale connections**: "node not found" errors come from connections that reference deleted or renamed nodes. Export the JSON, remove those connection entries, import to a copy, diff, then update.
- **Auto-fix**: some tooling repairs operator structure issues (for example a single-value flag on binary comparison operators). Preview the fixes first, then apply.
- Cannot fix: branch counts that do not match the number of outputs (three Switch rules but two connections), corrupt states the API rejects. Rebuild that section.

## 7. Report

State: the instance, the execution ids inspected, the cause in one sentence with the evidence (node, expression, input item), what was changed, which version is live, and what was not verified.
