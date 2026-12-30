# Google Cloud specifics

Commands are read-only unless marked; write commands belong in infrastructure code. Replace organization, billing account, project and region placeholders.

## Landing zone

- Organization node, folders such as `prod`, `nonprod`, `shared`, `sandbox`; one project per application per environment; a Shared VPC host project per environment owned by the platform team.
- People are managed in Cloud Identity or a federated identity provider and granted roles through groups only.
- Organization policies (guardrails), for example:

| Constraint | Effect |
|---|---|
| `constraints/iam.disableServiceAccountKeyCreation` | no downloadable service account keys |
| `constraints/iam.allowedPolicyMemberDomains` | IAM members only from your own domains |
| `constraints/storage.publicAccessPrevention` | buckets cannot be made public |
| `constraints/storage.uniformBucketLevelAccess` | no per-object ACLs |
| `constraints/compute.vmExternalIpAccess` | no external IPs on VMs (allowlist exceptions) |
| `constraints/sql.restrictPublicIp` | Cloud SQL without public IP |
| `constraints/gcp.resourceLocations` | resources only in approved locations |
| `constraints/iam.automaticIamGrantsForDefaultServiceAccounts` | default service accounts do not get Editor |

```bash
gcloud org-policies list --project=acme-prod
gcloud org-policies describe constraints/iam.disableServiceAccountKeyCreation --project=acme-prod
```

- Audit logs: Admin Activity is always on; enable Data Access logs for sensitive services; aggregated log sink at organization level to a logging project with a locked retention bucket.

## Identity and least privilege

- One service account per workload; never the default compute service account. Grant predefined or custom roles at the narrowest resource (bucket, secret, topic, dataset) rather than the project.
- No service account keys: attached service accounts on Cloud Run, functions and VMs; Workload Identity for GKE; Workload Identity Federation for CI/CD and other clouds, with an attribute condition that pins the repository and branch or environment.
- Basic roles (`roles/owner`, `roles/editor`) are for nobody's daily work; `roles/iam.serviceAccountUser` and `roles/iam.serviceAccountTokenCreator` only on specific service accounts, never project-wide.
- IAM Conditions for time-bound or resource-name-scoped grants; Privileged Access Manager or group-based elevation for admin tasks.
- Checks:

```bash
gcloud projects get-iam-policy acme-prod --format=json > iam.json
python3 scripts/iam_lint.py iam.json
gcloud recommender recommendations list --project=acme-prod --location=global \
  --recommender=google.iam.policy.Recommender --format='table(description,primaryImpact.category)'
gcloud iam service-accounts keys list --iam-account=app@acme-prod.iam.gserviceaccount.com --managed-by=user
gcloud asset analyze-iam-policy --organization=ORG_ID --identity='user:dev@example.com'
```

## Network

- Shared VPC with one subnet per region per tier; Private Google Access on private subnets; Private Service Connect or private services access for managed databases; Cloud NAT for egress from private instances.
- Hierarchical firewall policies at organization or folder level for baseline denies, VPC firewall rules by network tags or service accounts for the rest; no `0.0.0.0/0` to SSH or RDP. Admin access through IAP TCP forwarding (`gcloud compute ssh VM --tunnel-through-iap`).
- VPC Service Controls perimeters around projects holding sensitive data to block exfiltration through Google APIs.
- VPC Flow Logs on; Cloud Armor in front of external HTTP(S) load balancers.

```bash
gcloud compute instances list --filter='networkInterfaces[].accessConfigs[].natIP:*' --format='table(name,zone)'
gcloud compute firewall-rules list --filter='sourceRanges=0.0.0.0/0 AND direction=INGRESS' --format='table(name,network,allowed[].map().firewall_rule().list())'
gcloud sql instances list --format='table(name,settings.ipConfiguration.ipv4Enabled)'
```

## Resilience and backup

- Cloud SQL: high availability (regional) configuration, automated backups with point-in-time recovery, deletion protection, cross-region read replica for regional recovery.
- Cloud Storage: dual-region or multi-region buckets for critical data, object versioning, soft delete, retention policy with Bucket Lock for backups and logs.
- Firestore and Spanner: point-in-time recovery and scheduled backups; Spanner multi-region configurations for regional failure.
- Backup and DR Service or scheduled snapshots for VM disks, copied to another region; backups in a separate project with restricted access.

```bash
gcloud sql instances describe acme-db --format='yaml(settings.availabilityType,settings.backupConfiguration)'
gcloud storage buckets describe gs://acme-backups --format='yaml(versioning_enabled,retention_policy,soft_delete_policy)'
```

## Labels and cost

- Labels (`owner`, `env`, `service`, `cost-center`, `data-classification`) flow into billing data; resource manager tags are a separate mechanism used for policy conditions and firewall rules. Enforce required labels in IaC checks or custom organization policy constraints.
- Export billing data to BigQuery for analysis by label, project and SKU.
- Budgets per billing account filtered to projects, with actual and forecast thresholds (write, normally in IaC):

```bash
gcloud billing budgets create --billing-account=000000-000000-000000 \
  --display-name=acme-prod-monthly --budget-amount=500USD \
  --filter-projects=projects/acme-prod \
  --threshold-rule=percent=0.5 --threshold-rule=percent=0.8 --threshold-rule=percent=1.0 \
  --threshold-rule=percent=1.0,basis=forecasted-spend
gcloud billing budgets list --billing-account=000000-000000-000000      # read-only check
```

- Budget notifications can publish to Pub/Sub for automated responses (for example scaling down non-prod); budgets themselves never stop spend.
- Common cost levers: committed use discounts after stable usage, Spot VMs for batch, Cloud Run with scale to zero and request-based billing, Autoclass or lifecycle rules for storage, partitioned and clustered BigQuery tables with maximum bytes billed set, rightsizing recommendations.
