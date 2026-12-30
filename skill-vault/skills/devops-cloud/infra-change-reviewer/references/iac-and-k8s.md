# IaC plans, Kubernetes manifests and Helm charts

Evidence commands and checklists for the three declarative change types. Every command here reads; none applies, installs or changes cluster or cloud state.

## IaC plan (Terraform, OpenTofu and similar)

Review the plan, not only the source: the plan shows the real effect, including drift, computed replacements and changes from module or provider upgrades.

### Evidence

```bash
terraform show -no-color tfplan > plan.txt          # human-readable, from the author's saved plan
terraform show -json tfplan > plan.json             # machine-readable (tofu show -json for OpenTofu)
python3 RECIPE_DIR/scripts/plan_summary.py plan.json --required-tags environment,owner
python3 RECIPE_DIR/../infra-as-code/scripts/tf_security_scanner.py <dir> --recursive   # source scan, if present
```

Only pasted text available: `grep -E '^\s+# .* (will be|must be)' plan.txt` lists every resource action, and the last line `Plan: X to add, Y to change, Z to destroy.` gives the counts; `-/+` marks a replacement and `# forces replacement` names the attribute. Do not run `init` or `apply` for the review; run `plan` only when the caller asks and the backend is already initialized.

### Mandatory summary

- Counts: add, change, destroy, replace, and every destroyed or replaced address.
- Risk level with the reason, matched against the stated intent: an address that changes but is not in the intent is a finding.
- Validation commands the author should run after apply (read-only).
- Rollback strategy: revert the code and review the revert plan; restore data from a snapshot or backup; state surgery (`state mv`, `state rm`, `import`) only as a last resort after `terraform state pull > backup.tfstate`.

### Checklist

| Check | Severity when it fails |
|---|---|
| Destroy or replace of a stateful resource (database, bucket, disk, key, DNS zone, queue) without a backup, migration plan and explicit intent | Critical |
| Hard-coded secret in code, variables, outputs or plan; secret attribute not marked sensitive | Critical / High |
| Admin port (SSH, RDP, remote shell) or database or cache port open to `0.0.0.0/0` or `::/0` | Critical |
| Change set does not match the intent (unexpected destroys, unrelated resources) | High |
| An update opens a rule that was internal to `0.0.0.0/0` or `::/0`, even on 80 or 443 (`newly_public` in `plan_summary.py`) | High |
| Audit logging (cloud audit trail, activity log) turned off or removed | Medium |
| Plan reverts drift that was a manual or emergency fix (check `resource_drift` and recent incident notes) | High |
| IAM policy with `Action: "*"`; storage or database public access turned on; encryption turned off | High |
| Local state, or remote state without locking or encryption, for a shared environment; one state for several environments | High |
| Rename that shows as destroy plus create (use a `moved` block or `state mv` instead) | High |
| Provider or module versions unpinned (`~>` missing), module source not pinned to a tag or commit | Medium |
| Stateful resource without `lifecycle { prevent_destroy = true }`; downtime-sensitive replacement without `create_before_destroy` | Medium |
| Required tags missing (environment, owner or team, service, cost center) | Low (Medium when policy requires them) |
| New recurring cost (instances, NAT gateways, load balancers, managed databases, public IPs) not stated; estimate with a cost estimation tool if one is installed | Info |

### Apply discipline

Approve only the saved plan that was reviewed: `apply tfplan`, never a fresh `plan` followed by `apply -auto-approve`. A saved plan becomes stale when state changes; re-review after re-planning. Production applies need the author's change window and a named person who can roll back.

## Kubernetes manifests

### Evidence

```bash
kubectl diff -f <dir-or-file>                          # exact diff against live objects (exit 1 = differences)
kustomize build <overlay> | kubectl diff -f -          # kustomize overlays
kubectl apply --dry-run=server -f <dir-or-file>        # admission webhooks and policy engines reject here
kubectl auth can-i --list -n <ns> --as=system:serviceaccount:<ns>:<sa>   # effective RBAC of a service account
```

Without cluster access, `kubectl apply --dry-run=client` only checks syntax; record "admission and policy not checked" as residual risk.

### Checklist

| Check | Severity when it fails |
|---|---|
| Deleting a CustomResourceDefinition (deletes every object of that kind), a namespace, or a PVC whose volume has `reclaimPolicy: Delete` | Critical |
| `privileged: true`, `hostPID`, `hostIPC`, writable `hostPath`; RBAC with `*` verbs or resources, or cluster-admin bound to a workload | Critical |
| Secret values in a ConfigMap or a plain manifest committed to the repo | Critical |
| Change to an immutable field (Deployment selector labels, StatefulSet `volumeClaimTemplates`, Service `clusterIP`): apply fails or needs delete and recreate | High |
| Service changed to `LoadBalancer` or `NodePort`, or a new Ingress host, exposing something that was internal | High |
| New default-deny NetworkPolicy without an explicit egress allow for cluster DNS (port 53) and required flows | High |
| `hostNetwork: true`; containers without `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`, seccomp `RuntimeDefault` | High / Medium |
| No resource requests and limits, no readiness and liveness probes on a changed workload | Medium |
| PodDisruptionBudget with `minAvailable` equal to replicas (blocks node drains), or none for a multi-replica service | Medium |
| Image tag `latest` or unpinned; `imagePullPolicy: Always` with a mutable tag | Medium |

Rollback: `kubectl rollout undo deploy/<name>` restores the previous pod template only; ConfigMap, Secret, CRD and RBAC changes need the previous manifest re-applied, so ask for it to be kept with the change. GitOps: revert the commit.

## Helm chart change

### Evidence

```bash
helm lint <chart> -f <values.yaml>
helm template <release> <chart> -n <ns> -f <values.yaml> > rendered.yaml   # then apply the Kubernetes checklist to rendered.yaml
helm get manifest <release> -n <ns> > live.yaml && diff -u live.yaml rendered.yaml
helm get values <release> -n <ns> --all                                    # values actually in use
python3 RECIPE_DIR/../container-orchestration/scripts/values_validator.py <values.yaml> --output json   # if present
python3 RECIPE_DIR/../container-orchestration/scripts/chart_analyzer.py <chart> --security             # if present
```

### Checklist

| Check | Severity when it fails |
|---|---|
| Secret as a default in `values.yaml` | Critical |
| `pre-upgrade` or `pre-install` hook running a data migration: `helm rollback` does not undo it | High |
| Selector label template changed (immutable on upgrade) | High |
| New values keys that templates do not use, or used keys missing from `values.yaml` (silent misconfiguration) | Medium |
| Subchart or dependency version unpinned; chart `version` not bumped with a template change | Medium / Low |
| Upgrade command without `--atomic` or `--wait` and a timeout, so a failed rollout stays half-applied | Medium |

Rollback: `helm rollback <release> <revision> -n <ns>` after checking `helm history`; it does not roll back CRDs or data changes made by hooks.
