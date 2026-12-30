---
name: infra-as-code
description: "Write or refactor Terraform/OpenTofu code: module design, remote state and locking, import existing resources, drift detection, IaC security scan, tagging, plan/apply flow. Türkçe: IaC yazma, Terraform modülü, state yönetimi, kaynak import, drift. Apply öncesi inceleme değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Infrastructure as code

Write declarative infrastructure code (Terraform or OpenTofu: modules, state, providers, imports) that is safe to change and easy to maintain, catch mistakes early with offline scanners, and tie every change to a saved, reviewed plan with tagging, cost and rollback written down.

## When to use

- Writing or refactoring `.tf` code: a new module, a new environment, provider or module upgrades, splitting a large state.
- Setting up or migrating remote state, locking and environment isolation.
- Bringing manually created resources under code (import), or detecting and reconciling drift.
- Hardening IaC: secrets, least-privilege IAM, open network rules, encryption, tags, deletion protection.
- Defining the plan/apply flow for a repository (local and CI).

## When not to use

- Independent pre-apply review of someone else's plan output or infra diff: use `infra-change-reviewer`.
- Choosing which cloud services or architecture to use: use `cloud-platform`.
- Kubernetes objects inside a cluster (Deployments, charts): use `container-orchestration`.
- Writing the CI workflow YAML itself: use `ci-pipelines` (this skill defines the steps it must run).
- Host configuration on servers (packages, systemd, SSH): use `server-administration`.

## Steps

1. **Clarify before changing anything.** Answer, or ask:
   - State: backend type, locking available, backups or versioning, workspace or directory per environment.
   - Scope: target environment, change window, blast radius and dependents, approval requirements.
   - Access: how the provider authenticates (short-lived federation or workload identity preferred; no long-lived keys).
   - Change type: create, modify, delete or replace; any data migration; how hard the rollback is.

   Then prove the target with read-only commands before writing: `terraform workspace show`, `terraform state list | head`, and the provider's identity check (for example `aws sts get-caller-identity`, `gcloud config list`, `az account show`). Never infer the account or environment from file names.
2. **Pick the tool and layout.** Terraform and OpenTofu share HCL, providers and state format; OpenTofu is open source (MPL 2.0) and adds client-side state encryption. Use one tool per state and the same binary in CI and locally (`tofu` replaces `terraform` in every command below). Layout:

   | Situation | Layout |
   |---|---|
   | One app, one team, fewer than about 20 resources | Flat root module |
   | Several environments, shared patterns | `environments/<env>/` roots calling `modules/<name>/` |
   | Many environments and stacks with identical structure | A wrapper tool for DRY backend and inputs, only when 3+ environments justify another binary |

   One state per environment and per blast-radius unit (network, data, compute), and a separate cloud account, project or subscription per environment. Details: [references/module-patterns.md](references/module-patterns.md).
3. **Design modules.**
   - Files: `main.tf`, `variables.tf`, `outputs.tf`, `versions.tf`, optional `locals.tf`, `data.tf`, `README.md` with a usage example.
   - Variables: `description`, `type` (object types for related settings), `validation` where values are constrained, `sensitive = true` for secrets, defaults only for optional settings.
   - Outputs: only what consumers need (IDs, ARNs, endpoints), each with a description; secrets marked sensitive or not exported.
   - Composition: provider configuration and backends only in root modules; pass values into child modules explicitly instead of hidden data lookups; keep nesting shallow.
   - `for_each` with stable keys over `count` for anything keyed; `count` only for identical, order-free copies or on/off toggles.
   - Pin module sources: registry modules with `version = "~> X.Y"`, git sources with `?ref=<tag or commit>`.
   - snake_case names without the provider prefix (`aws_s3_bucket.logs`, not `aws_s3_bucket.s3_logs`).
4. **Pin versions.** `required_version` and `required_providers` with `~>` constraints in `versions.tf`; commit `.terraform.lock.hcl`; upgrade providers in a separate change with `init -upgrade` and a reviewed plan.
5. **Set up state safely.** Remote backend with locking, encryption at rest and versioning; never commit state files or plan files; restrict who can read state (it contains secrets in plain text, `sensitive` only hides them from output). Refactor with `moved` blocks instead of `state mv`, remove from management with `removed` blocks instead of `state rm`, and `terraform state pull > backup.tfstate` before any manual state operation. Decision tree, backend snippets, migration and locking: [references/state-management.md](references/state-management.md).
6. **Write it secure by default.**
   - No credentials, passwords or tokens in code or variable defaults: generate them (`random_password` or a provider-managed secret) or read them from a secret store, and mark them sensitive.
   - Least privilege: no `"*"` actions or resources in policies, conditions where possible.
   - No `0.0.0.0/0` or `::/0` ingress on SSH, RDP, databases, caches or management ports; public exposure only through a load balancer and only when intended.
   - Encryption at rest and in transit on storage, databases and volumes; public access blocks on buckets; audit logging on.
   - `lifecycle { prevent_destroy = true }` and provider deletion protection on stateful resources; `create_before_destroy` where a replacement must not cause downtime.
   - Tags or labels on everything: provider default tags with at least `environment`, `owner` (team), `service` and `cost-center`.
7. **Import existing resources** with `import` blocks and generated configuration, then trim the generated code to the attributes the user actually set, and finish only when the plan shows no changes. Procedure, disambiguation and pitfalls: [references/import-and-drift.md](references/import-and-drift.md).
8. **Run the plan/apply discipline.** For each change:
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   terraform fmt -check -recursive
   terraform init -input=false
   terraform validate
   python3 "$SKILL_DIR/scripts/tf_module_analyzer.py" .            # add --child for reusable modules
   python3 "$SKILL_DIR/scripts/tf_security_scanner.py" . --recursive --fail-on high
   terraform plan -input=false -out=tfplan
   terraform show -no-color tfplan > plan.txt                      # the human-readable change set
   ```
   Summarize the plan (counts of add, change, destroy and every replacement `-/+`), compare it with the intent, and stop on any unexpected destroy or replacement of a data-bearing resource. `terraform apply tfplan` only after explicit approval, and only the saved plan that was reviewed; never `apply -auto-approve` on an unreviewed plan. Pipeline layout (validate, scan, plan, cost, policy, approval, apply, drift job): [references/plan-apply-pipeline.md](references/plan-apply-pipeline.md).
9. **Detect drift** on a schedule with `plan -detailed-exitcode` (exit 2 means changes) and reconcile deliberately: apply code, accept reality with `-refresh-only`, import, or narrowly `ignore_changes` attributes owned by another system. See [references/import-and-drift.md](references/import-and-drift.md#drift).
10. **Write the change record** in the output format below, then run the finishing checks in [references/cloud-baseline.md](references/cloud-baseline.md).

Output format for every change:

```
Plan summary: <create|modify|delete|replace> in <env>/<stack>; add <n>, change <n>, destroy <n>; replacements: <list or none>
Risk: <low|medium|high>; blast radius: <what depends on it>; data loss possible: <yes/no and why>
Cost impact: <estimated monthly delta, or "not estimated: <reason>">
Validation: fmt, validate, analyzer, security scan (<counts>), plan saved as tfplan
Rollback: <revert commit and re-apply | restore state version | targeted recreate>, tested: <yes/no>
```

## Verification

```bash
SKILL_DIR=<directory containing this SKILL.md>
terraform fmt -check -recursive && terraform validate
python3 "$SKILL_DIR/scripts/tf_module_analyzer.py" envs/prod --fail-on high
python3 "$SKILL_DIR/scripts/tf_module_analyzer.py" modules/network --child --fail-on high
python3 "$SKILL_DIR/scripts/tf_security_scanner.py" . --recursive --fail-on high
tflint --recursive                       # optional linter
checkov -d . --compact                   # optional open-source scanner (or: trivy config .)
terraform plan -input=false -detailed-exitcode -out=tfplan; echo "exit=$?"   # 0 none, 1 error, 2 changes
```

Done when formatting and validation pass, the scanners report no finding at or above the agreed level (or each one is accepted in writing with a reason), the saved plan matches the intended change exactly, and the change record is filled in. After an approved apply, a fresh `plan -detailed-exitcode` returns 0. Without credentials for `plan`, report the offline checks and mark the plan as not verified.

## Pitfalls

- `count` indexes shift: removing an item in the middle destroys and recreates every later resource. Use `for_each`.
- Renaming a resource or moving it into a module without a `moved` block destroys and recreates it.
- `sensitive = true` hides values in output only; state and saved plan files still contain them. Treat both as secrets.
- Workspaces share code and backend: it is easy to apply to the wrong one. Print `terraform workspace show` in the same command sequence as `apply`, or use separate directories.
- `force-unlock` while another run is active corrupts state; confirm no process holds the lock first.
- `-target` is for emergencies; routine targeted applies leave the rest of the graph unreconciled.
- Broad `ignore_changes` hides real drift; scope it to single attributes owned elsewhere.
- Unpinned providers or a missing lock file let a new major version change behavior between plan and apply.
- Generated import configuration contains every default; leaving it bloats the code and creates diffs on the next provider upgrade.
- Some changes force replacement (names, subnets, encryption settings): read every `-/+` and `forces replacement` line before approving.

## Requirements

- Terraform or OpenTofu CLI, and provider credentials for `plan` (read-only credentials are enough for planning in most providers).
- `python3` 3.8+ (standard library only) for `scripts/tf_security_scanner.py` and `scripts/tf_module_analyzer.py`; both are offline text heuristics.
- Optional open-source tools: a linter (tflint) and a static IaC scanner (checkov or trivy config).
- Optional cost estimation: a cost-estimation CLI for IaC usually needs an API key; without one, skip the step and write "not estimated" in the change record. No other paid service.

## References

- [references/module-patterns.md](references/module-patterns.md): flat, environment and registry layouts, root and child module examples, variable and output patterns, for_each versus count, anti-patterns.
- [references/state-management.md](references/state-management.md): backend decision tree and snippets, environment isolation, locking, migration, refactoring with `moved` and `removed`, state security.
- [references/import-and-drift.md](references/import-and-drift.md): import workflow, keeping only user-set attributes, disambiguation table, drift sources and reconciliation.
- [references/plan-apply-pipeline.md](references/plan-apply-pipeline.md): provider-neutral pipeline stages, saved plan handoff, drift job, cost and policy gates.
- [references/cloud-baseline.md](references/cloud-baseline.md): provider-neutral finishing checks (accounts, identity, network, encryption, tags, budgets).
- `scripts/tf_security_scanner.py`: hardcoded secrets, wildcard IAM, open sensitive ports across common providers, missing encryption, public access, sensitive variables; secret values are masked in its output; `--recursive`, `--strict`, `--fail-on`, `--demo`.
- `scripts/tf_module_analyzer.py`: layout, version pins (Terraform, providers, modules), backend for root versus child, variables and outputs, naming, count over keyed collections, tags, `prevent_destroy`; `--child`, `--fail-on`, `--demo`.
