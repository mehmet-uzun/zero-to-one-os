# Engagement authorization

Fill out before any active testing. Save to `engagement/authorization.md`. No signed
acknowledgement, no active scanning.

---

**Engagement ID:** <short slug>
**Operator:** <name of the person driving this session>
**Date opened:** <ISO 8601 timestamp>
**Engagement window:** <start> through <end>

## Target

- In-scope URL(s): https://...
- In-scope host(s): host.example.com, api.host.example.com
- In-scope network(s) (CIDR, internal lab only): 10.0.0.0/24

## Authorization basis (pick one; keep written evidence for anything but ownership)

- [ ] Operator owns the application and infrastructure being tested.
- [ ] Written authorization from <name, role, organization, date>; document at <path/link>.
- [ ] Dedicated test/staging instance the operator controls, no other users connected.

## Out of scope (must not be tested)

- Production systems unless explicitly listed above with written sign-off.
- Third-party APIs / SaaS the application calls into (payment, OAuth, object storage, ...).
- Other tenants if the target is multi-tenant.
- Cloud metadata endpoints (169.254.169.254, metadata.google.internal, ...) unless
  explicitly included above AND owned by the operator.
- Destructive payloads (DROP/DELETE, file writes outside test dirs) without per-action approval.
- Bot-detection / CAPTCHA bypass, active social engineering, phishing, physical security.
- Automated credential submission / credential stuffing. Any login uses the operator's own
  test accounts, driven by the operator, not automated credential transmission by the agent.

## Constraints

- Rate limit: <N> req/s per host. Default 5/s (200 ms gap).
- Hours: <none> | only between HH:MM and HH:MM local.
- Notify-before categories: <e.g. anything that writes data, anything touching auth>.

## Acknowledgement

By approving this engagement the operator confirms:

1. The targets above are authorized for active testing by the stated basis.
2. Testing may produce 4xx/5xx responses, log noise, alerts, and rate-limit triggers.
3. The operator is responsible for consequences of testing targets that are NOT correctly
   authorized.
4. The operator revokes authorization (by stopping the engagement) if scope changes, the
   window ends, or any off-scope behavior is observed.

**Operator signature (typed name):** ________________
**Confirmed at:** <ISO 8601 timestamp>
