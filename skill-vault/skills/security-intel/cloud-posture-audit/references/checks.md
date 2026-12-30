# Read-only checks per cloud

All commands list or describe only. Run them with the audit identity, never an admin one. Redirect output to a scratch file and mask identifiers before quoting.

## Identity and scope

| Cloud | Commands |
|---|---|
| AWS | `aws sts get-caller-identity`, `aws ec2 describe-regions --query 'Regions[].RegionName'` |
| GCP | `gcloud auth list`, `gcloud projects list`, `gcloud config list project` |
| Azure | `az account show`, `az account list -o table` |

## Public entry points

| Check | AWS | GCP | Azure |
|---|---|---|---|
| Object storage public access | `aws s3api list-buckets`; per bucket `get-public-access-block`, `get-bucket-policy-status`, `get-bucket-acl` | `gcloud storage buckets list`; `gcloud storage buckets get-iam-policy gs://B` and look for `allUsers`, `allAuthenticatedUsers` | `az storage account list` and check `allowBlobPublicAccess`; `az storage container list --account-name A --auth-mode login` and `publicAccess` |
| Open firewall rules | `aws ec2 describe-security-groups --query "SecurityGroups[?IpPermissions[?contains(IpRanges[].CidrIp, '0.0.0.0/0')]]"` | `gcloud compute firewall-rules list --filter="sourceRanges:0.0.0.0/0 AND direction=INGRESS"` | `az network nsg list` and `az network nsg rule list` for source `*` or `Internet` |
| Public databases and search | `aws rds describe-db-instances --query 'DBInstances[?PubliclyAccessible]'`, `aws es list-domain-names` then describe | `gcloud sql instances list --format=json` and `ipConfiguration.ipv4Enabled` / authorized networks | `az sql server firewall-rule list`, `az postgres flexible-server list` |
| Listeners without TLS | `aws elbv2 describe-listeners --load-balancer-arn ...` and look for HTTP | `gcloud compute forwarding-rules list` and target proxies | `az network application-gateway list` and listener protocols |
| Public images and snapshots | `aws ec2 describe-snapshots --owner-ids self --restorable-by-user-ids all` | `gcloud compute images list --no-standard-images` and IAM | `az snapshot list` and access policy |

Sensitive ports to flag when open to the internet: 22, 3389, 3306, 5432, 6379, 9200, 27017, 2375, and any admin UI port.

## IAM blast radius

| Check | AWS | GCP | Azure |
|---|---|---|---|
| Admin-level grants | `aws iam list-entities-for-policy --policy-arn arn:aws:iam::aws:policy/AdministratorAccess` | `gcloud projects get-iam-policy P` and look for `roles/owner`, `roles/editor` on users and service accounts | `az role assignment list --all` for Owner and Contributor at wide scopes |
| Wildcard policies | `aws iam list-policies --scope Local`, then `get-policy-version` and look for `"Action":"*"` or `"Resource":"*"` | custom roles: `gcloud iam roles list --project P` then `describe` | `az role definition list --custom-role-only true` |
| Stale keys | `aws iam generate-credential-report` then `get-credential-report` (decode, check last-used and rotation age) | `gcloud iam service-accounts keys list --iam-account SA` (user-managed keys) | `az ad app credential list --id APP` |
| Broad trust or impersonation | `aws iam list-roles` and inspect `AssumeRolePolicyDocument` for `*` principals or foreign accounts | `gcloud iam service-accounts get-iam-policy SA` for `serviceAccountTokenCreator` / `serviceAccountUser` | `az role assignment list` for managed identities and `Managed Identity Operator` |
| Root or owner MFA | root row of the credential report | org-level 2-step verification is an admin console setting; record "not verifiable via CLI" | `az ad` / conditional access via the portal; record "not verifiable via CLI" if no permission |

## Hygiene

| Check | AWS | GCP | Azure |
|---|---|---|---|
| Audit logging | `aws cloudtrail describe-trails` and `get-trail-status` (multi-region, log validation) | `gcloud projects get-iam-policy P --format=json` for auditConfigs; `gcloud logging sinks list` | `az monitor diagnostic-settings list --resource ...`, activity log export |
| Default encryption | `aws ec2 get-ebs-encryption-by-default`, `aws s3api get-bucket-encryption` | `gcloud compute disks list --format='table(name,diskEncryptionKey)'`; CMEK usage per service | `az disk list --query '[].encryption'`, storage account `encryption` |
| Key management | `aws kms list-keys`, `get-key-rotation-status` | `gcloud kms keys list --location L --keyring K` and rotation period | `az keyvault list`, `az keyvault key list` |

## IaC mapping rules

| Class | Test | Action |
|---|---|---|
| defined | The resource block exists in code and carries the risky setting | Edit the code; show `terraform plan` diff |
| drifted | Code exists, `terraform plan` shows a change on that attribute (or a console change is evident) | Flag drift; decide the source of truth; fix code or reconcile; never patch the console |
| unmanaged | No resource block or state entry | Propose `import` plus the fix; list as a human decision if ownership is unclear |

Quick state check: `terraform state list | grep <name>` and `terraform plan -refresh-only -lock=false` (read-only). Do not run `apply`, `state rm` or `import` yourself; produce the commands for the team.

## Optional scanners (report mode only)

`trivy config <iac-dir>`, `checkov -d <iac-dir>`. They read files, not the account; use them to cross-check code and never enable auto-fix flags.
