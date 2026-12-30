# Cloud baseline and finishing checks

Referenced from `SKILL.md` step 10. Provider-neutral rules for what IaC should enforce; service selection itself belongs to `cloud-platform`.

## Before you call a change done

- [ ] The saved plan matches the intended change: no unexpected create, update, delete or replacement.
- [ ] No ingress from `0.0.0.0/0` or `::/0` unless the endpoint is intentionally public (and then only through a load balancer or gateway on 80/443).
- [ ] Every new resource carries the required tags or labels: `environment`, `owner`, `service`, `cost-center` (provider default tags where available).
- [ ] Monthly cost impact estimated, or stated as "not estimated" with the reason.
- [ ] Encryption at rest and in transit on new storage, databases, queues and volumes.
- [ ] Stateful resources have deletion protection or `prevent_destroy`.
- [ ] Secrets come from a secret store or are generated; none in code, variables' defaults or outputs.
- [ ] The security scanner and module analyzer report nothing at or above the agreed level.
- [ ] Rollback written down.

## Account and identity

- Separate accounts, projects or subscriptions for production, staging and development; blast radius stops at the account boundary.
- Humans use federated single sign-on with MFA; no long-lived access keys for people or pipelines. Pipelines and workloads use short-lived credentials from identity federation or workload identity.
- Least privilege: specific actions on specific resources, conditions (source network, tags) where supported; review policies regularly; no wildcard actions in production.
- Break-glass access exists, is logged and alerts when used.

## Network

- Private subnets for compute and data, public subnets only for load balancers and gateways, spread across at least two zones.
- Service-to-service traffic on private networking; no public endpoints for internal services.
- Segment with security groups or firewall rules per tier; default deny.
- Administrative access through a bastion or session manager, never SSH or RDP open to the internet.

## Data protection

- Encryption at rest with provider-managed or customer-managed keys; TLS for data in transit.
- Object storage blocks public access by default and uses versioning for anything important; lifecycle rules move cold data to cheaper tiers.
- Automated backups with a retention period that matches the recovery objective (at least 7 days for databases), plus a tested restore.

## Logging and audit

- Control-plane audit logs enabled in every account and retained (for example one year), written to a separate, write-protected location.
- Access logs for state buckets and other sensitive stores.

## Cost

- Budget alerts per account at 50%, 80% and 100% of the monthly budget.
- Tags on everything so costs can be attributed; untagged resources are a finding.
- Right-size from measured usage; commitments (reserved capacity, savings plans) only for steady-state load; spot or preemptible capacity for fault-tolerant batch work.
- Remove unused resources: unattached volumes, idle load balancers, stale snapshots and old images.

## Reliability

- Health checks at every layer (load balancer, instance or container, application, database).
- Autoscaling on a metric that reflects load (CPU, requests, queue depth).
- Managed services over self-hosted when the operational trade-off favors it.
- Multi-zone by default; multi-region only when the recovery objective requires it, with the failover tested.
