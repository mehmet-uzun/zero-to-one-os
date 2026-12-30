# Domain email authentication reference

Detail for step D of the skill: SPF, DKIM, DMARC records, the staged rollout to `p=reject`, report triage and maintenance. DNS changes are made by the domain owner after approval; the audit itself only reads.

## Where the records live

| Record | Name | Type | Example |
|---|---|---|---|
| SPF | `example.com` (each sending host name) | TXT | `v=spf1 ip4:192.0.2.0/24 include:_spf.mailer.example -all` |
| DKIM | `<selector>._domainkey.example.com` | TXT or CNAME to the provider | `v=DKIM1; k=rsa; p=MIIBIjANBg...` |
| DMARC | `_dmarc.example.com` | TXT | `v=DMARC1; p=none; rua=mailto:dmarc@example.com` |
| External report authorization | `example.com._report._dmarc.reports.example` | TXT (published by the report receiver) | `v=DMARC1` |
| Null MX (does not receive mail) | `example.com` | MX | `0 .` |
| MTA-STS (optional) | `_mta-sts.example.com` plus a policy file on `https://mta-sts.example.com/.well-known/mta-sts.txt` | TXT | `v=STSv1; id=20260901` |
| TLS-RPT (optional) | `_smtp._tls.example.com` | TXT | `v=TLSRPTv1; rua=mailto:tls@example.com` |

## SPF

| Term | Meaning | Counts toward the 10-lookup limit |
|---|---|---|
| `ip4:` / `ip6:` | Authorize an address or range | no |
| `a`, `a:host` | Addresses of the domain's A/AAAA record | yes |
| `mx`, `mx:host` | Addresses of the domain's MX hosts | yes |
| `include:domain` | Evaluate another domain's SPF | yes, plus everything inside it |
| `exists:` | Macro-based check | yes |
| `ptr` | Reverse DNS match; deprecated by RFC 7208 | yes |
| `redirect=domain` | Use another domain's SPF when nothing else matched | yes |
| `exp=` | Explanation text on fail | no |
| `-all` / `~all` / `?all` / `+all` | Fail / softfail / neutral / pass everything else | no |

Rules that bite:
- Exactly one `v=spf1` record per name; two records is a permerror.
- At most 10 DNS-querying terms in the whole evaluation, includes counted recursively; more is a permerror and DMARC sees SPF as failing. At most 2 void lookups (names with no answer).
- `+all` (or a bare `all`) authorizes the whole internet. `?all` gives no protection.
- `~all` vs `-all`: with DMARC enforcing, `~all` is acceptable and avoids some receivers rejecting forwarded mail on SPF alone before DMARC can use a valid DKIM signature. `-all` is stricter and fine when every sender is known. Decide consciously.
- Every host name used as an envelope sender (for example `bounce.example.com`) needs its own SPF.

Building the record:
1. List every sending source: mail platform, marketing, transactional, CRM, ticketing, invoicing, HR, monitoring and alerting, website forms, printers and scanners, on-premise relays.
2. Own servers: `ip4:`/`ip6:`. Each service: the exact `include:` from that provider's current documentation (values change; do not copy from old examples).
3. Count lookups with `email_auth_audit.py check`. Over budget: remove unused includes, replace an include with `ip4:` ranges only for your own stable servers, or move a service to a subdomain (`news.example.com`) with its own SPF and DKIM. Flattening a provider's include into IPs goes stale when the provider changes ranges; avoid unless automated.
4. Publish at the apex (and each envelope host), end with `~all` during discovery.

Sender inventory template:

| Service | Purpose | Envelope domain | SPF include | DKIM selector, `d=` | Aligned |
|---|---|---|---|---|---|
| Mail platform | staff mail | example.com | | | |
| Marketing | newsletters | | | | |
| Transactional | receipts, resets | | | | |
| CRM / ticketing | sales, support | | | | |

## DKIM

- Let each provider sign with `d=` your domain ("custom domain DKIM"), usually by publishing CNAME records they give you. Signatures with the provider's own domain do not align.
- Key size: RFC 8301 requires at least 1024-bit RSA and recommends 2048-bit; SHA-1 signing is not acceptable. Use 2048-bit RSA (or Ed25519 alongside RSA when the platform supports it).
- Self-hosted signer (the private key file must stay on the signing server with restrictive permissions, never in a repository or ticket):
  ```bash
  openssl genrsa -out dkim.key 2048
  openssl rsa -in dkim.key -pubout -outform DER | base64 | tr -d '\n'   # value for p=
  ```
  Publish `v=DKIM1; k=rsa; p=<value>` at `<selector>._domainkey.example.com`; split long values into 255-character strings if the DNS panel requires.
- Selectors cannot be listed from DNS. Get them from the `s=` tag of a real `DKIM-Signature` from each service.
- Rotation every 6-12 months: publish a new selector, switch signing, keep the old key published for about a week so mail in transit still verifies, then revoke it with an empty `p=`.

## DMARC

| Tag | Required | Values | Notes |
|---|---|---|---|
| `v` | yes | `DMARC1` | Must be first |
| `p` | yes | `none`, `quarantine`, `reject` | Policy for the domain |
| `sp` | no | same as `p` | Subdomain policy; defaults to `p` |
| `rua` | no | `mailto:` list | Aggregate (daily XML) reports. External mailbox needs the `_report._dmarc` authorization record |
| `ruf` | no | `mailto:` list | Per-failure reports; rarely sent, may contain personal data |
| `pct` | no | 0-100 | Fraction subject to policy; applied inconsistently by receivers |
| `adkim`, `aspf` | no | `r` (default), `s` | Relaxed allows subdomains of the org domain |
| `fo` | no | `0`, `1`, `d`, `s` | Failure report options (`1` = report if any method fails) |

The DMARC revision (DMARCbis) replaces `pct` with a `t=y` test flag and adds `np` (policy for non-existent subdomains). Receivers that do not know the new tags ignore them, so it is safe to add them next to the classic tags; do not rely on either `pct` or `t` as a safety net, rely on the reports.

Mailbox providers now require authentication from bulk senders (thousands of messages a day to their users): SPF and DKIM, a DMARC record of at least `p=none`, and the `From` domain aligned with SPF or DKIM. Check the current requirements of the providers your recipients use.

## Staged rollout

| Stage | Record (add your `rua`) | Minimum duration | Exit gate |
|---|---|---|---|
| 0. Inventory and fix | none yet, or keep current | 1-2 weeks | Every known sender listed, SPF within 10 lookups, custom DKIM on each sender |
| 1. Monitor | `v=DMARC1; p=none; rua=mailto:dmarc@example.com; fo=1` | 2-4 weeks | All known sources aligned in reports; unknown sources classified |
| 2. Quarantine, partial | `p=quarantine; pct=25` | 1-2 weeks | No legitimate source in failing list; no user complaints |
| 3. Quarantine, full | `p=quarantine` | 2 weeks | Aligned pass at least 98-99% of legitimate volume |
| 4. Reject, partial | `p=reject; pct=25` | 1-2 weeks | Same gate, no new failing legitimate source |
| 5. Reject, full | `p=reject; sp=reject` | ongoing | Monthly report review |

Advance only on report evidence, never on elapsed time alone. Before each step, announce it to whoever owns the sending services, and add any new sender before it starts sending.

Rollback (keep it written next to the change request):
1. Revert one step: lower `pct`, or `reject` to `quarantine`, or `quarantine` to `none`. TTL decides how fast receivers see it; use a short TTL (300-3600 s) during the rollout.
2. Find the failing source in the aggregate reports.
3. Fix its SPF include or DKIM signing, confirm in the next report cycle.
4. Resume from the step that failed.

## Aggregate report triage

```
report (daily XML per receiver) -> email_auth_audit.py report <files>
  aligned pass (SPF or DKIM aligned)  -> nothing to do
  authenticated but not aligned       -> legitimate service using its own domain:
                                         custom DKIM d=your domain, or custom return-path
  own DKIM present but failing        -> forwarding or mailing list modified the message
                                         (consider ARC trust), or a broken signer
  no authentication at all
     known service                    -> add SPF include and DKIM (shadow IT: onboard or stop it)
     unknown source                   -> spoofing; enforcement will handle it, record the IPs
```

Reports arrive compressed (`.xml.gz`, `.zip`) from many receivers; the script parses them offline, refuses DOCTYPE or entity declarations, and caps size. A hosted DMARC report service is optional (convenient dashboards, paid tiers); the script plus a mailbox is enough for small domains.

## Domains that never send mail

Publish immediately, no ramp needed:
```
example.org.                 TXT  "v=spf1 -all"
_dmarc.example.org.          TXT  "v=DMARC1; p=reject; sp=reject; adkim=s; aspf=s"
example.org.                 MX   0 .
*._domainkey.example.org.    TXT  "v=DKIM1; p="
```
Add an `rua` if you want to see spoofing attempts.

## Maintenance cadence

| When | What |
|---|---|
| Weekly during rollout, monthly after | Review aggregate reports for new sources and failures |
| On every new sending service | Add SPF include and custom DKIM before go-live; re-run `check` |
| Every 6-12 months | Rotate DKIM keys; re-verify the sender inventory |
| Yearly | Full audit: SPF lookup count, unused includes, policy, subdomains, parked domains, MTA-STS |

## Validation checklist

- [ ] `email_auth_audit.py check` shows no CRITICAL or HIGH issue.
- [ ] SPF DNS lookups 10 or fewer, a single record.
- [ ] Every sending service signs with `d=` your domain, 2048-bit RSA.
- [ ] DMARC record valid, `rua` receiving data (external `rua` authorized).
- [ ] A test message from each service shows `spf=pass`, `dkim=pass header.d=example.com`, `dmarc=pass` in the recipient's `Authentication-Results`.
- [ ] Aggregate reports: legitimate volume aligned before each policy step.
- [ ] No legitimate mail quarantined or rejected after the final step.

## Standards

RFC 7208 (SPF), RFC 6376 (DKIM), RFC 8301 (DKIM algorithm and key size update), RFC 8463 (Ed25519 for DKIM), RFC 7489 (DMARC) and its revision DMARCbis, RFC 8601 (Authentication-Results), RFC 8617 (ARC), RFC 7960 (DMARC and indirect mail flows), RFC 7505 (null MX), RFC 8461 (MTA-STS), RFC 8460 (TLS-RPT). Guidance: NIST SP 800-177 Rev. 1 "Trustworthy Email", M3AAWG email authentication best practices.
