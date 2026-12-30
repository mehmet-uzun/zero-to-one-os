# Azure specifics

Commands are read-only unless marked; write commands belong in infrastructure code. Replace tenant, subscription, resource group and region placeholders.

## Landing zone

- Microsoft Entra ID tenant, management group hierarchy such as `platform` (identity, management, connectivity), `landing-zones` (`corp`, `online`), `sandbox`, `decommissioned`; one subscription per workload per environment; resource groups per lifecycle unit.
- Azure Policy assigned at management group scope as guardrails, for example: allowed locations, require a tag and inherit tags from the resource group, storage accounts disable public network access, deny public IPs on network interfaces in corp landing zones, Key Vault soft delete and purge protection, diagnostic settings to the central Log Analytics workspace.
- Activity Log and Entra sign-in and audit logs exported to a central workspace in the management subscription; Defender for Cloud plans on for production subscriptions.

```bash
az account management-group list --output table
az policy assignment list --scope /providers/Microsoft.Management/managementGroups/landing-zones --output table
az policy state list --subscription <subscription-id> --filter "complianceState eq 'NonCompliant'" \
  --query "[].{policy:policyDefinitionName, resource:resourceId}" --output table
```

## Identity and least privilege

- People: Entra groups, Conditional Access requiring MFA, Privileged Identity Management for time-bound activation of privileged roles, emergency access accounts excluded from Conditional Access and monitored.
- Workloads: managed identities (system-assigned per resource, or user-assigned when several resources share one identity); no client secrets for Azure-hosted workloads.
- CI/CD: workload identity federation (federated credentials on a user-assigned managed identity or app registration) bound to the exact repository and environment; no stored client secrets.
- RBAC at the narrowest scope (resource or resource group); data-plane roles (Storage Blob Data Reader, Key Vault Secrets User, Service Bus Data Sender) instead of Contributor; Owner, User Access Administrator and Role Based Access Control Administrator never on workloads; custom roles without `Microsoft.Authorization/*/write`.
- Checks:

```bash
az role assignment list --all --include-inherited --output json > assignments.json
python3 scripts/iam_lint.py assignments.json
az role definition list --custom-role-only true --output json > custom-roles.json
python3 scripts/iam_lint.py custom-roles.json
az ad sp list --all --query "[?passwordCredentials || keyCredentials].{name:displayName, appId:appId}" --output table
```

  Schedule Entra access reviews for privileged groups and role assignments.

## Network

- Hub-and-spoke (or Virtual WAN): shared firewall, gateways and DNS in the hub, one spoke VNet per workload and environment, peered to the hub.
- Subnets per tier with network security groups; application security groups instead of IP lists; no inbound rules from `Internet` or `*` to management ports.
- Private Endpoints with private DNS zones for PaaS services (storage, SQL, Key Vault, Service Bus) and public network access disabled on them.
- Egress through Azure Firewall or NAT Gateway; Azure Bastion or just-in-time VM access for admin sessions.
- VNet flow logs to the central workspace; WAF on Front Door or Application Gateway for public HTTP; DDoS protection for public endpoints that need it.

```bash
az network public-ip list --query "[].{name:name, rg:resourceGroup, ip:ipAddress}" --output table
az network nsg list --query "[].securityRules[?access=='Allow' && direction=='Inbound' && (sourceAddressPrefix=='*' || sourceAddressPrefix=='Internet')].{rule:name, port:destinationPortRange}" --output table
az storage account list --query "[].{name:name, publicNetwork:publicNetworkAccess, blobPublic:allowBlobPublicAccess}" --output table
```

## Resilience and backup

- Zone-redundant SKUs for production (zone-redundant App Service plans, zone-redundant SQL, ZRS or GZRS storage).
- Azure SQL: point-in-time restore, long-term retention, failover groups across regions; Cosmos DB continuous backup and multi-region accounts where required.
- Storage: GZRS or RA-GZRS for critical data, blob versioning, soft delete, immutability policies for backups and logs.
- Recovery Services or Backup vaults with soft delete, immutable vaults, cross-region restore; vaults in a separate subscription with restricted access.

```bash
az backup vault list --query "[].{name:name, rg:resourceGroup}" --output table
az sql db show --resource-group acme-prod-rg --server acme-sql --name acme --query "{zoneRedundant:zoneRedundant, backupRedundancy:requestedBackupStorageRedundancy}"
```

## Tags and cost

- Required tags through Azure Policy (deny or append), and inherit tags from the resource group so new resources get them; tags appear in Cost Management analysis.
- Budgets per subscription or resource group; notifications at 50, 80 and 100% actual and 100% forecast are configured on the budget resource (`Microsoft.Consumption/budgets` in Bicep or Terraform, or the portal). The CLI can create the budget amount itself (write):

```bash
az consumption budget create --budget-name acme-prod-monthly --amount 500 --category cost \
  --time-grain monthly --start-date <YYYY-MM-01> --end-date <YYYY-MM-01>
az consumption budget list --output table                               # read-only check
```

- Cost anomaly alerts in Cost Management for each production subscription; scheduled exports to storage for long-term analysis.
- Common cost levers: Azure Advisor cost recommendations (`az advisor recommendation list --category Cost`), reservations or savings plans after stable usage, Spot VMs for interruptible work, auto-shutdown for dev VMs, serverless or consumption tiers for spiky workloads, storage lifecycle management to cool and archive tiers, deleting unattached disks and idle public IPs.
