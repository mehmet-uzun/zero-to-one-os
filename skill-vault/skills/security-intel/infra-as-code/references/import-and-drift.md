# Import and drift

Referenced from `SKILL.md` steps 7 and 9. Importing and reading live resources are read-only against the cloud; applying is not. Discovery calls may need broad read permissions: use read-only credentials.

## Import workflow

1. **Find the exact resource.** Search by name across the accounts or projects in scope with the provider's read-only CLI or inventory service. If exactly one match exists, continue. If several resources share the name, stop and present a disambiguation table:

   | # | Name | Type | Account / project | Group / region | Location |
   |---|---|---|---|---|---|
   | 1 | acme-data | object storage bucket | prod | rg-prod / eu-west-1 | EU |
   | 2 | acme-data | object storage bucket | dev | rg-dev / eu-west-1 | EU |

   Ask which one; never guess. If nothing matches, suggest close names and the type filter used.
2. **Declare the import** (Terraform 1.5+ and OpenTofu):
   ```hcl
   import {
     to = aws_s3_bucket.data
     id = "acme-data"
   }

   import {
     for_each = var.legacy_subnets          # map of key => subnet id (newer versions)
     to       = aws_subnet.private[each.key]
     id       = each.value
   }
   ```
3. **Generate configuration**, then review it:
   ```bash
   terraform plan -generate-config-out=generated.tf
   ```
4. **Keep only what the user configured.** Generated code lists every attribute, including provider defaults and computed values. Compare each attribute with the provider default and keep only values that differ from it (custom network rules, lifecycle policies, encryption settings, access policies, tags). Remove computed and read-only attributes. Replace environment-specific values with variables. Move the trimmed blocks into the proper files and modules.
5. **Converge.** Run `terraform plan` and resolve every diff by adjusting code until the plan shows no changes for the imported resources. An import is not finished while the plan wants to change or replace it.
6. **Protect it.** Add `prevent_destroy` or deletion protection to imported stateful resources, and tags if they were missing (that tag change is a separate, reviewed apply).

The CLI form (`terraform import <address> <id>`) writes state immediately and cannot be reviewed in a plan; prefer `import` blocks. Imported resources may expose secrets in state: confirm the backend's access controls first.

Rules for export-style work (turning a whole existing environment into code):

- Never modify the existing resources during the export; it is a read-only operation.
- Never log or print connection strings, keys or secret values found while reading configuration.
- Confirm before overwriting existing IaC files.
- Document manual steps that cannot be expressed as code.

## Drift

Drift is any difference between real infrastructure and the state or code.

### Detect

```bash
terraform plan -detailed-exitcode -input=false -lock=false     # 0 = in sync, 1 = error, 2 = changes
terraform plan -refresh-only                                   # what changed outside IaC, without proposing fixes
```

Run detection on a schedule per state (for example weekdays, read-only credentials, `-lock=false` so it never blocks a real apply) and alert on exit code 2. Capture the exit code directly, not through a pipe:

```bash
set +e
terraform plan -detailed-exitcode -input=false -lock=false -no-color > drift.log 2>&1
code=$?
set -e
if [ "$code" -eq 2 ]; then echo "drift detected, see drift.log"; elif [ "$code" -ne 0 ]; then echo "plan failed"; exit 1; fi
```

### Common sources

| Source | Example | Prevention |
|---|---|---|
| Console or CLI changes | Someone edits a firewall rule by hand | Restrict write access to the pipeline role; break-glass access logged |
| Autoscaling and controllers | Instances or node pools managed by another controller | Manage the group, not individual instances |
| Other tools | Configuration management edits tags | Agree on ownership per attribute |
| Upstream changes | Base image or AMI deprecated | Data sources with filters, scheduled updates |

### Reconcile

| Option | When | Command |
|---|---|---|
| Restore the code's intent | The manual change was wrong | Normal reviewed `plan` + `apply` |
| Accept reality into state | The manual change is right and the code is updated to match | Update code, then `apply -refresh-only` (reviewed) |
| Import | A new resource was created by hand and should be managed | `import` block |
| Ignore an attribute | Another system owns that single attribute | `lifecycle { ignore_changes = [<attribute>] }` |

Record each reconciliation decision in the change record. Repeated drift on the same resource means ownership is unclear; fix the process, not only the state.
