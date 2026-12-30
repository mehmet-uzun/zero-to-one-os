# Finding template (one per confirmed issue)

Mirror the security-scan finding shape: proof-based, reproducible, one at a time. Only
record a finding as confirmed when you have observable evidence; otherwise mark it a
candidate pending verification and do not assign a CVSS score.

---

**ID:** F-001
**Title:** <short title>
**Severity:** <CVSS 3.1 for confirmed only> | candidate (no CVSS)
**CWE:** <one CWE>
**Category:** authn | session | object-level-authz (IDOR) | function-level-authz | injection | misconfiguration

**Affected endpoint(s):** <method + path, parameter>

**Status:**
- [ ] L1 identified (pattern/signal only, no behavior change)
- [ ] L2 candidate (reachable, but a defense appears in place)
- [ ] L3 confirmed (observable behavior change, non-destructive proof)

**Evidence (non-destructive proof):**
- Request: <method, URL, relevant headers; redact any token to its first 4 characters>
- Response: <status, relevant excerpt; redact other users' PII>
- Reproduction: <minimal, non-destructive repro step the operator can repeat>

**Impact:** <concrete impact statement; if none can be written, lower the severity>

**Remediation:** <specific fix>

---

Redaction: full credential/token values and other users' PII never go into the report or
chat; keep them in a gitignored evidence file. Your own test values are fine to keep.
