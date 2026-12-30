# Asset and control categories

A lightweight checklist to keep threat models consistent. Pick only what applies and prefer concrete, system-specific items over the category names.

## Asset categories

- User data: personal data, content, uploads.
- Authentication artifacts: passwords, tokens, sessions, cookies.
- Authorization state: roles, policies, ACLs.
- Secrets and keys: API keys, signing keys, encryption keys.
- Configuration and feature flags.
- Models and weights (ML systems), prompts and tool definitions (LLM systems).
- Source code and build artifacts.
- Audit logs and telemetry.
- Availability-critical resources: queues, caches, rate limits, compute budgets.
- Tenant isolation boundaries and tenant metadata.

## Security control categories

- Identity and access: authentication, authorization, session handling, mutual TLS, key rotation.
- Input protection: schema validation, parser hardening, upload scanning, sandboxing.
- Network safeguards: TLS, network policies, web application firewall, rate limiting, denial-of-service controls.
- Data protection: encryption at rest and in transit, tokenization, redaction.
- Isolation: process sandboxing, container boundaries, tenant isolation, seccomp.
- Observability: audit logs, alerting, anomaly detection, tamper resistance.
- Supply chain: dependency pinning, SBOMs, provenance, signing.
- Change control: CI checks, deployment approvals, configuration guardrails.

## Mitigation phrasing

Tie every mitigation to a location and a control type. Patterns:

- "Enforce schema at <boundary> for <payload> before <component>."
- "Require an authorization check for <action> on <resource> in <service>."
- "Isolate <parser or component> in a sandbox with <resource limits>."
- "Rate limit <endpoint> by <key> and apply burst caps."
- "Encrypt <data> at rest using <key management> and rotate <keys>."
- "Log <security event> with <actor and resource> to <tamper-evident store> and alert on <condition>."

## From mitigation to requirement

For each mitigation write a security requirement that can be tested:

- ID `SR-xx`, the threat IDs it addresses, the control and its location.
- An acceptance check (a test, a configuration assertion or a review item).
- Owner and status (proposed, in progress, done, accepted).
- Residual risk: what remains once it is done, and who accepted it if the status is accepted.
