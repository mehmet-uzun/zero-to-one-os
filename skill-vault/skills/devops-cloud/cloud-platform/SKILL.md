---
name: cloud-platform
description: "Choose and design cloud services: compute, storage, database, queue, serverless; least-privilege identity, network boundaries, multi-region and backup, cost tagging, waste review and budget alerts. Türkçe: bulut mimarisi, bulut servisi seçimi, en az yetki, sunucusuz. IaC yazımı için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Cloud platform

Design a workload's cloud footprint provider-neutrally first, then map it to one provider: pick compute, storage, database, messaging and serverless services from written requirements, give every human and workload least-privilege identity, draw network boundaries, match resilience and backups to RTO and RPO targets, and make cost visible with tags, budgets and an estimate, delivered as a design record that infrastructure code can implement.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/iam_lint.py --help`.

## When to use

- Choosing services for a new workload or component: containers vs functions vs VMs vs Kubernetes, object vs block vs file storage, relational vs key-value vs document database, queue vs pub/sub vs stream.
- Designing account, project or subscription structure, identity and access (roles, workload identity, CI federation, guardrails) and reviewing IAM policies for least privilege.
- Designing network boundaries: VPC or VNet layout, subnets, private endpoints, egress control, admin access.
- Serverless and event-driven designs: function triggers, retries, dead-letter queues, concurrency, cold starts.
- Multi-AZ, multi-region and backup design from availability, RTO and RPO targets.
- Cost tagging scheme, budget alerts, anomaly detection and a monthly cost estimate for a design.

## When not to use

- Writing or refactoring Terraform or OpenTofu: use the infrastructure as code method (it implements the design produced here).
- Reviewing an IaC plan or change before apply: use the infra change reviewer.
- Auditing past spend, subscriptions and vendors: use the spend audit method. Technical waste in a running cloud account (idle, oversized, transfer) stays here: [references/cost-review.md](references/cost-review.md).
- Kubernetes manifests, Helm charts, pod failures: use the container orchestration method.
- SLO definition, burn-rate alerts, restore drills as recurring practice: use the reliability and SLO method.
- A leaked key or secret rotation: use the secrets management method.
- Single Linux servers (systemd, SSH, firewall rules on the host): use the server administration method.

## Steps

1. **Write the requirements down.** Workload type and traffic profile (average, peak, spikiness), latency target, availability target, RTO and RPO per data store, data classification and residency, compliance obligations, monthly budget, team skills and existing provider footprint. Where something is unknown, state the assumption explicitly; the design is only as good as this table.
2. **Set up the landing zone.** Separate accounts, projects or subscriptions per environment (at least prod and non-prod) and for shared services (logging, security, networking). Organization guardrails (service control policies, organization policies or Azure Policy) deny the dangerous things centrally: disabling audit logs, public storage, unapproved regions, long-lived keys. Audit logging on everywhere and shipped to a separate logging account or project with retention. Budgets exist before the first resource.
3. **Choose services per component.** Default to managed services, then serverless or serverless containers, then managed Kubernetes, then VMs, moving down only for a written reason (runtime limits, steady high utilization, special hardware, team skills). For each component record the choice, why, the rejected alternative and the main limit. Decision tables: [references/service-selection.md](references/service-selection.md); provider mapping: the provider files below.
4. **Design identity for least privilege.** Humans: SSO with groups, MFA, short sessions, no daily admin; time-bound elevation and a sealed break-glass account. Workloads: one identity per service, permissions limited to the specific actions and resource ARNs or names it uses, no long-lived access keys (instance or task roles, managed identities, workload identity). CI/CD: OIDC federation restricted to the exact repository and branch or environment. Resource policies deny public access by default. Lint every policy with `python3 scripts/iam_lint.py policy.json`, then the provider's analyzer, and review unused permissions after 30 to 90 days.
5. **Draw network boundaries.** One VPC or VNet per environment across at least two availability zones; public subnets hold only load balancers and NAT; application and data tiers in private subnets with no public IPs; managed services reached through private endpoints; security groups or NSGs reference each other instead of CIDR ranges; egress through NAT or a firewall with an allowlist where data exfiltration matters; admin access through the provider's session manager or identity-aware proxy instead of open SSH or RDP; flow logs on; a WAF in front of public HTTP endpoints. Avoid overlapping CIDRs with any network you may peer with.
6. **Apply serverless patterns where chosen.** Idempotent handlers, timeouts shorter than the caller's, bounded retries with a dead-letter queue, reserved or maximum concurrency to protect downstream databases (connection pooling proxy for relational databases), batching for stream and queue triggers, provisioned capacity only for measured cold-start problems. Details: [references/serverless-patterns.md](references/serverless-patterns.md).
7. **Match resilience to RTO and RPO.** Pick the topology per tier from the table below; production stateful services are multi-AZ unless the risk is accepted in writing. Backups: automated, point-in-time recovery for databases, versioning for object storage, copies in a separate account or project and a second region, immutability (vault lock, object lock, immutable vaults) against ransomware and account compromise. A backup counts only after a restore was tested; schedule the drill with the reliability method.
8. **Make cost visible and bounded.** Mandatory tags or labels on every resource: `owner`, `env`, `service`, `cost-center`, `data-classification` (lowercase keys, enforced by policy, activated for cost allocation). Budgets per account or project and environment with alerts at 50%, 80% and 100% of actual spend and 100% of forecast, routed to the owning team; anomaly detection on. Estimate monthly cost per component with the provider's calculator and list the assumptions; check the usual surprises: NAT data processing, cross-AZ and internet egress, idle load balancers and IPs, log ingestion, provisioned database capacity. Budgets alert, they do not stop spending; use quotas or automation where a hard cap is required.
9. **Plan the observability baseline.** Audit logs, resource metrics and alarms for saturation and errors, log retention per data class; application telemetry through the telemetry instrumentation method.
10. **Write the design record and hand off.** Diagram (Mermaid), requirements and assumptions table, component table (service, reason, rejected alternative, limits, monthly cost), identity matrix (principal, permissions, scope), network diagram, RTO/RPO table with backup method, copy location and drill date, tag and budget plan, open risks. Hand the implementation to the infrastructure as code method and the plan review to the infra change reviewer.

### Resilience topologies

| Topology | Typical RTO | Typical RPO | Relative cost | Use for |
|---|---|---|---|---|
| Single AZ, backups in another region | hours to a day | last backup (or PITR window) | 1x | dev, internal tools |
| Multi-AZ in one region | minutes (automatic failover) | seconds to zero | 1.3-2x | default for production |
| Multi-region backup and restore | hours | backup interval | +10-20% | regional disaster cover on a budget |
| Pilot light (data replicated, compute off) | tens of minutes to hours | seconds to minutes | +20-40% | important systems, moderate budget |
| Warm standby (scaled-down copy running) | minutes | seconds | +50-80% | revenue-critical systems |
| Active-active multi-region | near zero | near zero (conflict handling needed) | 2x+ | only with a proven need and a team that can operate it |

RTO, RPO and cost columns are rough orders of magnitude for orientation; the design's own estimate and a tested failover decide.

## Verification

- Every component in the design record has a chosen service, a reason, a rejected alternative and a monthly cost line; the requirements table has no blank cell without a stated assumption.
- `python3 scripts/iam_lint.py <policy files>` reports no high findings; the provider analyzer (policy validation, unused access, public access findings) agrees. Provider commands: [references/aws.md](references/aws.md), [references/gcp.md](references/gcp.md), [references/azure.md](references/azure.md).
- No resource in application or data tiers has a public IP or public endpoint; storage public access block or equivalent is on at account or organization level.
- Each data store maps to a backup method, a copy in another account or project and region, an immutability setting and a restore drill date; RTO and RPO targets are met by the chosen topology.
- Tag policy, budgets (with actual and forecast alerts) and anomaly detection are defined per account or project; the summed estimate fits the budget or the gap is flagged.
- Landing-zone guardrails are listed with the concrete policy that enforces each.
- Support script: `python3 scripts/iam_lint.py --self-test` passes.

## Pitfalls

- **Wildcard IAM** (`*` actions, `service:*`, `Resource: *` with write actions) and basic roles (Owner, Editor, Contributor) for workloads.
- **Long-lived access keys in CI** instead of OIDC federation; federation trust without a subject condition lets any repository assume the role.
- **Backups in the same account** are deleted together with everything else when that account is compromised.
- **Multi-region on paper:** replication configured but failover never exercised, DNS TTLs too long, secrets and quotas missing in the second region.
- **NAT and egress costs:** serverless functions or containers in private subnets pulling large data through NAT; use private endpoints (gateway endpoints for object storage where offered).
- **Cost tags not activated** for cost allocation, or applied inconsistently in case and spelling, make reports useless.
- **Budgets mistaken for limits:** an alert email does not stop a runaway job.
- **Serverless fan-out** exhausting database connections or downstream rate limits; cap concurrency.
- **Default network** used for production; overlapping CIDRs that block later peering.
- **Regional gaps:** not every service, instance type or GPU exists in every region; quotas are per region and need increase requests ahead of launches.
- **Managed Kubernetes for a small team** with a handful of services: high fixed cost and operational load compared with serverless containers.
- **Shared responsibility:** a provider's compliance attestation covers its layer, not your configuration.

## Requirements

- No dependency for the method. Provider CLIs (`aws`, `gcloud`, `az`) are optional for read-only checks; account access with read permissions is needed to verify an existing environment.
- Pricing calculators and analyzers are free provider tools; cost figures in the design are estimates with stated assumptions.
- `scripts/iam_lint.py`: Python 3.8+, standard library only, offline. Run `python3 scripts/iam_lint.py --help`.

## References

- [references/service-selection.md](references/service-selection.md): decision tables for compute, storage, databases, messaging, and the cross-provider service map.
- [references/cost-review.md](references/cost-review.md): waste review of a running environment: search order, savings ranked by risk, what not to cut.
- [references/serverless-patterns.md](references/serverless-patterns.md): triggers, idempotency, retries and dead-letter queues, concurrency, cold starts, orchestration, when not to use serverless.
- [references/aws.md](references/aws.md), [references/gcp.md](references/gcp.md), [references/azure.md](references/azure.md): provider-specific landing zone, identity, network, backup, tagging, budget and verification commands.
