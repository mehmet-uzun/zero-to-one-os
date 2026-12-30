# Plan and apply pipeline

Referenced from `SKILL.md` step 8. Provider-neutral stages; translate them into the repository's CI system with `ci-pipelines`. The invariant: the exact plan a human approved is the plan that gets applied.

## Stages

| Stage | Trigger | Commands | Gate |
|---|---|---|---|
| Format and validate | Every change request touching IaC paths | `fmt -check -recursive`, `init -backend=false`, `validate` | Must pass |
| Lint and scan | Same | `tf_module_analyzer.py`, `tf_security_scanner.py --fail-on high`, optional `tflint`, `checkov` or `trivy config` | No new finding at or above the agreed level |
| Plan | Same, per affected state | `init`, `plan -out=tfplan`, `show -no-color tfplan`, `show -json tfplan > plan.json` | Plan posted to the change request; destroy and replace counts visible |
| Cost (optional) | Same | Cost-estimation CLI on the plan or code | Threshold on monthly increase; skipped and noted when no API key |
| Policy (optional) | Same | Policy-as-code engine on `plan.json` (encryption, tags, network rules, allowed regions) | Violations fail |
| Approval | After review | Protected environment with required reviewers | Named human approval |
| Apply | Merge to the main branch or manual dispatch | `apply tfplan` with the saved, approved plan artifact | Fails if state changed since the plan (stale plan) |
| Verify | After apply | `plan -detailed-exitcode` returns 0; smoke checks of the changed service | Must pass |
| Drift | Schedule | See import-and-drift.md | Alert on exit code 2 |

## Rules

- Authenticate CI with short-lived federated credentials (OIDC or workload identity); use a read-only role for plan and drift, and a write role only in the apply job of a protected environment.
- One concurrency group per state, so applies never overlap; the backend lock is the second line of defense.
- Store `tfplan` as a short-lived, access-restricted artifact; it contains secrets. With OpenTofu, encrypt plans as well as state.
- Apply only the saved plan. `apply -auto-approve` without a plan file re-plans at apply time and can apply something nobody reviewed.
- A stale plan (state changed after planning) must fail and be re-planned, never forced.
- Separate pipelines or jobs per environment; promotion goes dev, staging, prod with the same code revision.
- Never print secrets: avoid `TF_LOG=DEBUG` in CI, and do not echo variables.
- Any destroy or replacement of a data-bearing resource needs an explicit second confirmation in the approval note.

## Plan summary for the change request

```bash
terraform show -json tfplan | python3 -c '
import json, sys
plan = json.load(sys.stdin)
counts = {"create": 0, "update": 0, "delete": 0, "replace": 0}
for rc in plan.get("resource_changes", []):
    actions = rc["change"]["actions"]
    if actions == ["no-op"] or actions == ["read"]:
        continue
    key = "replace" if "delete" in actions and "create" in actions else actions[0]
    counts[key] = counts.get(key, 0) + 1
    if key in ("delete", "replace"):
        print(key.upper(), rc["address"])
print(counts)'
```

## Local workflow

```bash
terraform fmt -recursive
terraform init -input=false
terraform validate
terraform plan -input=false -out=tfplan
terraform show -no-color tfplan | less
# after explicit approval only:
terraform apply tfplan
terraform plan -detailed-exitcode       # expect 0
```

Rollback options, in order of preference: revert the commit and run the normal pipeline; restore a previous state version (versioned backend) when state, not infrastructure, was damaged; targeted recreate of a single broken resource with approval. Write the chosen option in the change record before applying, not after.
