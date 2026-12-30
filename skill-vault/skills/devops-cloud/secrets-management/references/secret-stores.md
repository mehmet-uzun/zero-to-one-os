# Secret stores and runtime access (optional)

Patterns for keeping production secrets out of files, images and CI variables. None of this is required to handle a leak; it is the target state after one.

## Choosing a store

| Situation | Choice |
|---|---|
| Single cloud | That cloud's managed secret manager: IAM-integrated, versioned, audit-logged, least operational work |
| Multi-cloud, hybrid or on-premises; dynamic database or cloud credentials, PKI, encryption as a service | A self-hosted secret server (Vault or its open-source fork OpenBao), run highly available with audit devices |
| Kubernetes-heavy | Either of the above, synced into the cluster by External Secrets Operator or mounted via the Secrets Store CSI driver |
| Small project, one server | Environment injected by the process manager from a root-only file (mode 600) outside the repository; move to a store when a second service or person needs it |
| Developer machines | Local `.env` (git-ignored) or a password manager CLI that injects variables at run time |

Self-hosted servers and most managed stores have free tiers or open-source editions; nothing here requires a paid product.

## Access patterns

1. **Fetch at startup through the SDK**, cache in memory, never write to disk.
2. **Sidecar or agent** authenticates and renders secrets to a shared in-memory volume.
3. **Init container** fetches before the main container starts.
4. **CSI volume** mounts secrets as files.

Never bake secrets into images, build arguments, committed config or long-lived CI variables.

Caching rules: in memory only; TTL shorter than the rotation interval (for example 5 minutes for a 30-day rotation); refresh on version-change events; log cache misses to debug rotations.

## Identity instead of stored credentials

- **CI to cloud:** OIDC federation. The job requests `id-token: write`, the cloud trusts tokens bound to the repository, branch or environment, and issues credentials that expire in minutes. Remove the stored cloud keys afterwards.
- **Workloads:** platform identity (instance roles, workload identity, Kubernetes service account binding) instead of keys in the environment.
- **People:** SSO login to the store with short sessions; no shared accounts.

## Policy

- One identity per service; no shared service accounts.
- Path-based least privilege: a service reads only its own paths; deny administrative paths explicitly; no wildcard grants.
- Production writes and policy changes require review; the root or break-glass credential is generated for a task and revoked after it.

## Audit

| Event | Keep for |
|---|---|
| Secret read, create, update | 1 year |
| Policy change | 2 years |
| Failed access | 1 year |
| Login, token create and revoke | 90 days |

Alert on: reads from new networks or identities, a read volume spike (more than 3x baseline for a path), human access outside working hours, denied requests from a service (policy drift or probing), tokens created with unusually long TTLs.

## Anti-patterns

| Anti-pattern | Risk | Instead |
|---|---|---|
| Secrets in source or committed config | Leaks through the repository, logs, error output | Store lookup at runtime |
| Long-lived static tokens (> 90 days) | Stale, unaccountable credentials | Short TTL or dynamic credentials |
| Shared service accounts | No per-consumer audit trail | One identity per service |
| Secrets as plain CI variables visible to every job | Exposed to fork builds and log mistakes | Environment-scoped secrets with reviewers, or OIDC |
| One person holds the only unseal or break-glass key | Recovery blocked | Split keys (for example 3 of 5) or KMS auto-unseal |
| No audit logging | Leaks cannot be scoped | Audit device or cloud audit log, retained |

## Migrating between stores

Dual-write to old and new, read from the new one with fallback to the old, cut over, then delete from the old store after a grace period. Automate copying; never move secrets by hand through chat or tickets.
