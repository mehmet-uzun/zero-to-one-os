# AWS specifics

Commands are read-only unless marked; write commands belong in infrastructure code, shown here only to name the API. Replace account IDs, regions and names; `111122223333` is a documentation placeholder.

## Landing zone

- AWS Organizations with organizational units such as `security`, `infrastructure`, `workloads/prod`, `workloads/nonprod`, `sandbox`; one account per environment per workload or team. Control Tower can bootstrap this.
- Humans sign in through IAM Identity Center (SSO) with groups and permission sets; no IAM users for people; root user locked with MFA and unused.
- Service control policies (guardrails) at the OU level, for example deny: leaving the organization, stopping or deleting CloudTrail, disabling GuardDuty, Config or Security Hub, actions outside approved regions (exempt global services), creating IAM user access keys, root user actions.
- Organization CloudTrail delivered to a log-archive account bucket with Object Lock; Config recorder on in every account and region in use.
- S3 Block Public Access at account level:

```bash
aws s3control get-public-access-block --account-id 111122223333
# write (IaC): put-public-access-block with all four settings true
```

## Identity and least privilege

- Workloads use roles, never access keys: EC2 instance profiles, ECS task roles, Lambda execution roles, EKS Pod Identity (or IRSA).
- One role per service; actions limited to what the code calls; `Resource` lists the specific ARNs; conditions such as `aws:SourceArn`, `aws:PrincipalOrgID`, `aws:SourceVpce` where they apply.
- CI/CD through an OIDC identity provider and `sts:AssumeRoleWithWebIdentity`; the trust policy pins the audience and the exact subject:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::111122223333:oidc-provider/<oidc-host>"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "<oidc-host>:aud": "sts.amazonaws.com",
        "<oidc-host>:sub": "repo:acme/app:environment:prod"
      }
    }
  }]
}
```

  The subject format depends on the CI system; never match it with a bare wildcard.
- Permission boundaries when teams may create their own roles; `iam:PassRole` only for specific role ARNs with an `iam:PassedToService` condition.
- Checks:

```bash
python3 scripts/iam_lint.py policy.json
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document file://policy.json
aws iam generate-service-last-accessed-details --arn arn:aws:iam::111122223333:role/acme-api
aws iam get-service-last-accessed-details --job-id <job-id>        # services never used: remove
aws iam generate-credential-report && aws iam get-credential-report --query Content --output text | base64 -d
```

  IAM Access Analyzer also offers external-access and unused-access analyzers at account or organization level; review their findings monthly.

## Network

- VPC per environment, subnets in at least two (prod: three) availability zones: public (load balancers, NAT), private (application), isolated (databases, no route to the internet).
- Gateway endpoints for S3 and DynamoDB (no hourly charge) in every VPC; interface endpoints for other services the private tiers call (hourly plus data charges, so add the ones in use).
- One NAT gateway per AZ in production for AZ independence; one shared NAT is acceptable in non-prod. NAT data processing is billed per GB.
- Security groups reference other security groups; no `0.0.0.0/0` on administrative ports; Session Manager for shell access instead of SSH bastions.
- VPC Flow Logs to the log-archive account; AWS WAF on ALB or CloudFront for public HTTP.

```bash
aws ec2 describe-instances --query 'Reservations[].Instances[?PublicIpAddress!=`null`].[InstanceId,PublicIpAddress]' --output text
aws ec2 describe-security-groups --query 'SecurityGroups[?IpPermissions[?IpRanges[?CidrIp==`0.0.0.0/0`]]].[GroupId,GroupName]' --output text
aws rds describe-db-instances --query 'DBInstances[?PubliclyAccessible==`true`].DBInstanceIdentifier'
```

## Resilience and backup

- RDS and Aurora: Multi-AZ, automated backups with point-in-time recovery, deletion protection; Aurora Global Database or cross-region read replicas for regional recovery.
- DynamoDB: point-in-time recovery on, global tables when multi-region writes are required.
- S3: versioning, lifecycle rules, Object Lock for backups and logs, cross-region replication for critical buckets.
- AWS Backup plans covering the resources by tag, copy jobs to a separate backup account and region, Backup Vault Lock in compliance mode for immutability.

```bash
aws backup list-backup-plans
aws backup list-protected-resources --query 'Results[].ResourceArn'
aws rds describe-db-instances --query 'DBInstances[].[DBInstanceIdentifier,MultiAZ,BackupRetentionPeriod,DeletionProtection]' --output table
```

## Tags and cost

- Tag policies in Organizations define allowed keys and values; SCP conditions on `aws:RequestTag` can require tags at creation for services that support it; the Config managed rule `required-tags` reports the rest.
- User-defined tags appear in cost reports only after activation as cost allocation tags:

```bash
aws ce list-cost-allocation-tags --status Inactive
# write: aws ce update-cost-allocation-tags-status --cost-allocation-tags-status TagKey=owner,Status=Active
```

- The tagging API lists only resources that are or were tagged; use the Config rule for complete coverage.
- Budgets with actual and forecast alerts (write, normally in IaC):

```bash
aws budgets create-budget --account-id 111122223333 \
  --budget '{"BudgetName":"acme-prod-monthly","BudgetLimit":{"Amount":"500","Unit":"USD"},"TimeUnit":"MONTHLY","BudgetType":"COST"}' \
  --notifications-with-subscribers '[
    {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":80,"ThresholdType":"PERCENTAGE"},
     "Subscribers":[{"SubscriptionType":"EMAIL","Address":"ops@example.com"}]},
    {"Notification":{"NotificationType":"FORECASTED","ComparisonOperator":"GREATER_THAN","Threshold":100,"ThresholdType":"PERCENTAGE"},
     "Subscribers":[{"SubscriptionType":"EMAIL","Address":"ops@example.com"}]}]'
aws budgets describe-budgets --account-id 111122223333          # read-only check
```

- Cost Anomaly Detection: a service-dimension monitor plus a subscription that notifies the owning team.
- Common cost levers: Graviton (Arm) instances where the software supports it, Savings Plans after a month of stable usage, Spot for fault-tolerant batch, S3 Intelligent-Tiering or lifecycle rules, right-sizing from Compute Optimizer, gp3 instead of gp2 volumes, deleting unattached volumes, old snapshots and idle Elastic IPs.
