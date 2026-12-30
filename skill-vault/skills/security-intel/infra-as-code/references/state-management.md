# State management

Referenced from `SKILL.md` step 5. State maps code to real resources and contains every attribute, including secrets, in plain text. Treat it like a credential store.

## Decision tree

```
Single developer, throwaway sandbox?  -> local state is acceptable; move to remote before anyone else touches it
Using a managed IaC platform?          -> its native backend (locking, encryption, history, access control built in)
Otherwise, by where the infrastructure lives:
  object storage of the same cloud     -> bucket backend with locking, versioning, encryption, restricted access
  self-hosted or other                 -> PostgreSQL or Consul backend, or an HTTP backend from your platform

Environment isolation:
  separate state per environment       -> recommended (directory per environment, or a backend key per environment)
  workspaces                           -> acceptable for simple, identical environments; weaker isolation
  one state for all environments       -> never
```

Split further by blast radius: network, data and compute in separate states, so a compute change cannot touch the database's state.

## Backend snippets

Object storage (AWS):

```hcl
terraform {
  backend "s3" {
    bucket       = "acme-tf-state"
    key          = "app/prod/terraform.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    use_lockfile = true          # native lock file (newer Terraform and OpenTofu); older setups use a DynamoDB lock table
    # kms_key_id = "<key arn>"   # customer-managed key, optional
  }
}
```

Bootstrap the bucket in a separate small configuration (or by hand, once): versioning on, encryption on, public access blocked, `prevent_destroy`, access restricted to the deploy roles.

```hcl
resource "aws_s3_bucket" "state" {
  bucket = "acme-tf-state"
  lifecycle { prevent_destroy = true }
}
resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "aws:kms" }
  }
}
resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
```

Object storage (GCP) and blob storage (Azure) lock natively:

```hcl
terraform {
  backend "gcs" {
    bucket = "acme-tf-state"
    prefix = "app/prod"
  }
}

terraform {
  backend "azurerm" {
    resource_group_name  = "acme-tfstate-rg"
    storage_account_name = "acmetfstate"
    container_name       = "tfstate"
    key                  = "app/prod/terraform.tfstate"
    use_azuread_auth     = true
  }
}
```

Partial configuration keeps environment-specific values out of code: `backend "s3" {}` plus `terraform init -backend-config=backend/prod.hcl`.

OpenTofu client-side state encryption encrypts state and plan files before they reach the backend:

```hcl
terraform {
  encryption {
    key_provider "pbkdf2" "main" {
      passphrase = var.state_passphrase      # from the environment or a secret store, never committed
    }
    method "aes_gcm" "main" {
      keys = key_provider.pbkdf2.main
    }
    state { method = method.aes_gcm.main }
    plan  { method = method.aes_gcm.main }
  }
}
```

Prefer a cloud KMS key provider over a passphrase in production, and back up the key: losing it loses the state.

## Environment isolation compared

| | Directories per environment | Workspaces |
|---|---|---|
| Isolation | Complete; a mistake in dev cannot touch prod | Shared code and backend |
| Provider or module versions | Can differ per environment (pin prod, iterate in dev) | Same for all |
| Wrong-environment risk | Low (you are in the directory) | High: check `terraform workspace show` before every apply |
| Duplication | Some | Little |

## Locking

Every backend used by more than one person or pipeline must lock. Without locking, two concurrent applies read stale state and create duplicates or lose track of resources.

```bash
terraform force-unlock <LOCK_ID>     # emergency only, after confirming no run holds the lock
```

The lock ID is printed in the "Error acquiring the state lock" message. CI should serialize applies per state (one concurrency group per environment and stack).

## Migration

```bash
terraform state pull > backup-$(date +%Y%m%d%H%M).tfstate   # always first
# edit the backend block, then:
terraform init -migrate-state        # copies state to the new backend after a prompt
terraform plan                       # must show no changes
```

`terraform init -reconfigure` ignores the old backend (no copy); use it only when the state already lives at the new location.

## Refactoring without destroying

```hcl
moved {
  from = aws_instance.web
  to   = module.compute.aws_instance.web
}

moved {
  from = aws_subnet.private[0]
  to   = aws_subnet.private["a"]
}

removed {
  from = aws_s3_bucket.legacy
  lifecycle { destroy = false }       # forget it, keep the real bucket
}
```

`moved` and `removed` blocks are reviewed in the plan like any other change; `terraform state mv` and `state rm` are immediate and invisible to review, so keep them for cases the blocks cannot express, with a state backup first. Splitting a state: `moved` cannot cross states; use `removed` in the old state plus `import` blocks in the new one.

## State security

1. Encrypt at rest (backend encryption, ideally a customer-managed key; or client-side encryption).
2. Restrict read access to deploy roles and a small group; reading state means reading every secret in it.
3. Version the bucket so a corrupted state can be restored from a previous version.
4. Audit access (object access logs or cloud audit logs); alert on unexpected reads.
5. Keep secrets out where possible: provider-managed secrets, write-only or ephemeral arguments where the provider and tool version support them, rotation after any suspected exposure. `sensitive = true` does not keep values out of state.
6. Never commit `*.tfstate`, `*.tfstate.backup`, plan files or `.terraform/` (add them to `.gitignore`).

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Error acquiring the state lock | Concurrent run or a crashed process | Wait; `force-unlock` only when no run is active |
| Backend configuration changed | Backend block edited | `init -migrate-state` (copy) or `-reconfigure` (no copy) |
| Resource already exists | Created outside IaC | Import it |
| Resource missing from the provider | Deleted outside IaC | Plan recreates it; or a `removed` block if it should stay gone |
| Very slow plan | Huge state | Split by blast radius; avoid `-target` as a workaround |
| Provider produced inconsistent result | Provider bug or API race | Retry; pin or bump the provider version |
| Applied to the wrong environment | Workspace confusion | Directories per environment; print the workspace in the apply step |
