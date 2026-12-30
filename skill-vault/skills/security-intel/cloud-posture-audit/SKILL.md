---
name: cloud-posture-audit
description: "Read-only audit of a live cloud account's security posture (AWS, GCP, Azure): public exposure, IAM blast radius, logging and encryption hygiene, each finding mapped to IaC. Türkçe: bulut güvenlik duruşu, canlı hesap denetimi, IaC sapması."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Cloud posture audit

Check a live cloud account with strictly read-only CLI calls, rank findings by exposure, map every finding to the infrastructure-as-code that should own it (defined, drifted or unmanaged), and put fixes in the IaC for the team to apply. Nothing in the account is changed by this skill.

## When to use

- The user wants to know how exposed a real AWS, GCP or Azure account is: public buckets, open ports, over-broad IAM, missing logging or encryption.
- They want live findings reconciled with Terraform or OpenTofu: what is in code, what drifted, what nobody manages.
- A pre-audit or post-incident check of configuration state, not of application code.

## When not to use

| The user wants | Use instead |
|---|---|
| Choose or design cloud services and architecture | `cloud-platform` |
| Write, refactor or import Terraform, remote state, plan/apply flow | `infra-as-code` |
| Independent review of a pending IaC plan or manifest diff before apply | `infra-change-reviewer` |
| Cluster, pod and Compose runtime policy | `container-orchestration` |
| Dependency, CI workflow or image supply-chain risk | `supply-chain-audit` |
| A leaked key found in the account, rotation | `secrets-management` |
| Whole-system threat model | `threat-model` |
| Active testing of a target (needs written authorization) | `authorized-dynamic-testing` |

## Hard rules

- Read-only: `describe`, `list`, `get`, `show`, `simulate` calls only. No `create`, `put`, `update`, `delete`, `attach`, `set`, `apply`, no `terraform apply`, no console clicking. Fixes are written into the IaC and handed over.
- Mask account, subscription and project identifiers to the last 4 characters in anything written. Never print credentials, keys, tokens or secret values; for secret-bearing resources record only that they exist and how they are configured.
- Use credentials the user already configured for this task, ideally a role limited to read-only audit permissions. If access is missing or too broad, report that instead of searching for other credentials.
- Respect intent: a public website bucket may be deliberate. Check tags, names and IaC comments or ask before calling it a defect.
- Ask which accounts and regions are in scope; default to those the IaC state uses.

## Steps

1. Confirm identity and scope: `aws sts get-caller-identity`, `gcloud auth list` and `gcloud config list project`, or `az account show`. Mask ids. Write down accounts, regions and the permission set in use.
2. Sweep the high-signal surfaces, most exposed first (commands per cloud in `references/checks.md`):
   - Public entry points: object storage public access settings and policies, firewall or security-group rules open to the internet on sensitive ports, public database and search endpoints, load balancer listeners without TLS.
   - IAM blast radius: principals with admin-level grants, wildcard actions or resources in customer-managed policies, stale or unused keys, overly broad trust or impersonation, service accounts with owner roles.
   - Hygiene: audit logging on and multi-region, default encryption for disks and storage, root or owner MFA, public snapshots and images.
3. Record each finding with: resource (masked), what is wrong, exposure class, and the exact read-only command that evidences it so anyone can re-run it.
4. Reconcile with the IaC repo. For each finding classify:
   - `defined`: the risky setting is in code; fix it there.
   - `drifted`: code says one thing, the account another; flag the drift, say which side is right, and fix the code or propose reconciling via the normal plan/apply flow.
   - `unmanaged`: not in code; propose importing it, then fixing.
   Use `terraform plan -lock=false` (read-only, no apply, no state lock) or a state search to decide. If plan needs state access the user has not granted, mark the classification "not verified".
5. Rank by exposure: internet-reachable, then cross-account or cross-project, then internal. A public data bucket outranks fifty tagging nits; say so plainly.
6. Prepare fixes as an IaC branch or patch with the plan output attached. Do not apply.
7. Deliver the report (format below) with coverage stated: which services, regions and accounts were checked and which were not.

## Report format

| Finding | Resource (masked) | Exposure | Evidence command | IaC status | Action |
|---|---|---|---|---|---|

Then: items that need a human decision (intentional exposure, risky migrations), coverage and blind spots, and the IaC branch or patch location.

## Verification

- Every row has an evidence command that is read-only and re-runnable; spot-check two by re-running them.
- No unmasked account id, key, token or secret value appears in the report or logs (`grep` the output for long digit runs and key prefixes).
- No write verb appears in the command history of the audit session.
- Each IaC claim names the file and resource block, or is marked "not verified".

## Pitfalls

- Reporting every scanner nit with equal weight; exposure ranking is the value.
- "Fixing" in the console: it creates drift and is out of scope.
- Treating a policy as safe because it looks restricted without checking conditions, resource scope and public-access overrides.
- Assuming one region or one project is the whole account.
- Running a scanner that writes or auto-remediates. Use scanners in report mode only, and ask before installing anything.
- Pasting full resource ARNs with account ids into a shared report.

## Requirements

Cloud CLI (`aws`, `gcloud` or `az`) configured with read-only audit permissions; Terraform or OpenTofu for the reconciliation step. Open-source scanners (for example trivy or checkov for IaC files) are optional and free. No paid service is needed.

## References

- `references/checks.md`: read-only command sets for AWS, GCP and Azure and the IaC mapping rules.
