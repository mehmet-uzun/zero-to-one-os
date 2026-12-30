---
name: authorized-dynamic-testing
description: "Authorized pentest or DAST of my own running app or staging with written scope: authn, session, object and function level authz, injection, misconfig. Static code scans: security-scan. Türkçe: yetkili sızma testi, dinamik güvenlik testi, staging'de yetki testi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Authorized dynamic testing

A phased, guardrailed checklist for dynamic security testing of a running application you
own or are authorized to test. Starts only with a written scope and authorization. The
default posture is read-only and non-destructive; every active request is scope-bounded.
This skill produces a security assessment, not a "PASS".

## When to use

- You have written authorization to test a running app, API, or staging instance, and you
  want to check authentication, session management, object-level and function-level
  authorization (IDOR / privilege escalation), input injection, and misconfiguration.
- You need reproducible, proof-based findings against a live target, not a code scan.

## When not to use

- Static scan of a repo, branch, PR diff or commit: use `security-scan`.
- Auditing a skill/plugin/MCP server or your own config before install: use
  `agent-extension-security-audit`.
- Dependency / CVE / supply-chain risk: use `supply-chain-audit`.
- Threat modeling a design: use `threat-model`.
- Any testing of a target you do not own and are not authorized to test: stop.

## Hard guardrails (read before every engagement)

1. **Authorization gate.** Before the first active request, confirm in writing (from the
   user/operator) that they own or are authorized to test the target. Record it in
   `engagement/authorization.md` (see `templates/authorization.md`). No acknowledgement, no
   active scanning. Reading a public page is fine; sending test traffic is not, until this
   is on file.
2. **Scope allowlist.** Keep `engagement/scope.txt` (see `templates/scope.txt`): one host
   or CIDR per line, no wildcards. Every active request must target an in-scope host. Check
   with `scripts/scope_check.py` before each request; default is out of scope.
3. **No production without paper.** Default targets are localhost, staging, or a dedicated
   test instance. Production only with explicit written sign-off listed in the authorization.
4. **Cloud metadata off by default.** Do not probe 169.254.169.254, metadata.google.internal,
   or equivalents unless the engagement explicitly includes it and the target is one you own.
5. **Non-destructive by default.** Default to read-only checks and minimal, reversible
   proofs. Anything that mutates beyond a single owned test row (DROP/DELETE, file writes,
   state changes) needs explicit per-action operator approval first.
6. **No credential submission, no bot-detection bypass.** The agent does not automate
   credential submission or credential stuffing, and does not bypass CAPTCHA or bot
   detection. Any login is performed by the operator with their own test accounts.
7. **Rate limit yourself.** Default 5 req/s (200 ms gap) per host unless the authorization
   sets otherwise.
8. **Authority of the report.** Even a clean run is "no exploitable issues found in scope X
   within time T using methods Y", never "the application is secure". Mirror that language.

## Steps

### Phase 0 - Scope and authorization
1. Create `engagement/{evidence,findings,reports}`.
2. Ask the operator to confirm target, ownership/authorization basis, and window; wait for
   an explicit "authorized". Record it with `templates/authorization.md`.
3. Build `engagement/scope.txt` from `templates/scope.txt`. Note out-of-scope items
   (production, third-party APIs, other tenants, metadata endpoints).

### Phase 1 - Recon (live, read-only)
4. For every target, before issuing it:
   `python3 <skill-dir>/scripts/scope_check.py --scope engagement/scope.txt --url <url>` —
   proceed only on IN-SCOPE. Re-check scope on any redirect target before following it.
   The script matches names; for a hostname that is in scope by name, also resolve it once
   (`dig +short <host>`) and confirm the address is the staging or test one you were
   authorized for, not a production address behind a CNAME.
5. Map the attack surface with read-only GETs: delivered response headers (security and
   cache headers, TLS), `robots.txt`, `sitemap.xml`, `.well-known/*`, visible endpoints and
   XHR/fetch calls, and the auth surface (login, registration, password reset, session
   cookie names, token format). Observe only; do not submit credentials.

### Phase 2 - Checklist testing (scope-bounded)
Work the categories below against in-scope targets. Stage candidates first; confirm with a
minimal, non-destructive proof. Promote a finding only on observable behavior.

- **Authentication:** account-lockout / throttling on repeated failures, password-reset
  token strength and reuse, MFA enforcement where expected, verbose auth error leakage.
  (Verify behavior; the operator drives any actual login with owned test accounts.)
- **Session management:** cookie flags (Secure, HttpOnly, SameSite), session fixation
  (session id rotates on privilege change), idle/absolute timeout, token (e.g. JWT)
  signature and expiry validation, logout invalidation.
- **Object-level authorization (IDOR):** using two of your own authorized test accounts,
  confirm account A cannot read or act on account B's objects by changing an id or reference.
- **Function-level authorization:** confirm a lower-privilege account cannot reach
  privileged endpoints or actions (vertical escalation), and business-logic steps cannot be
  skipped or replayed.
- **Input injection:** check input-handling endpoints for injection classes with the
  minimal non-destructive witness that proves reachability (e.g. a benign marker, a timing
  probe) — never a destructive payload. Destructive confirmation needs operator approval.
- **Misconfiguration:** default or exposed admin interfaces, directory listing, verbose
  errors / stack traces, missing security headers, exposed debug or `.git`/backup files,
  permissive CORS, exposed secrets in responses.

### Phase 3 - Findings and report
6. Record each confirmed issue with `templates/finding.md`: category, affected endpoint,
   non-destructive proof (request + response excerpt), reproduction step, impact,
   remediation. Redact credentials/tokens to their first 4 characters in any report text; full
   values and other users' PII go to a gitignored evidence file, not into the report or chat.
7. Assign CVSS only to confirmed (L3) findings; candidates (L1/L2) stay "pending
   verification" with no score.
8. Write the report under `engagement/reports/`: executive summary, scope, authorization,
   confirmed findings, not-confirmed candidates with what blocked them, out-of-scope
   observations, methodology, and explicitly what was NOT tested.

### When to stop
- The operator revokes authorization, the window ends, or scope changes.
- A candidate clearly impacts production data without destructive-testing approval.
- The target returns 503/429 storms — back off and reconvene.
- You find something outside the contracted scope — stop, document, report; do not pivot.

## Verification
- `python3 <skill-dir>/scripts/scope_check.py --scope templates/scope.txt --url
  https://staging.example.com/` exits 0 (IN-SCOPE); an off-scope host (e.g.
  `https://example.org/`) exits 1. A literal IP outside the CIDRs exits 1.
- `engagement/authorization.md` exists and is acknowledged before any active request.
- Every finding in the report has a reproducible, non-destructive proof.

## Pitfalls
- Skipping the authorization/scope step: unauthorized testing may be illegal.
- Following a redirect off-scope without re-checking the destination host.
- A CNAME that resolves a staging name to a production IP — check the resolved IP, not just
  the name.
- Treating a clean run as proof of security; report methods, coverage, and limitations.
- Writing destructive payloads or automating credential submission — both are out of scope
  here; escalate to a professional pentester if the engagement needs them.
