# Web and API: insecure and secure pairs

Stack-neutral patterns keyed to the OWASP Top 10 (2021) and the OWASP API Security Top 10 (2023). Use them when no stack reference matches, or next to one. Examples are short; adapt names to the codebase.

## Web application risks (OWASP Top 10 2021)

### A01 Broken access control
Detect: direct object references in URLs (`/users/1234/orders`), authorization enforced only in the client, routes without an ownership or role check.

```javascript
// INSECURE: any signed-in user reads any user's orders
app.get('/users/:id/orders', (req, res) => {
  res.json(db.query('SELECT * FROM orders WHERE user_id = ?', [req.params.id]))
})
// SECURE: the server checks the caller owns the resource
app.get('/users/:id/orders', (req, res) => {
  if (req.user.id !== req.params.id) return res.status(403).json({ error: 'Forbidden' })
  res.json(db.query('SELECT * FROM orders WHERE user_id = ?', [req.params.id]))
})
```
Checklist: server-side authorization on every sensitive operation; default deny; no security by obscure IDs; allowlist the fields a caller may set.

### A02 Cryptographic failures
Detect: sensitive data in plaintext, weak algorithms or modes (DES, ECB, MD5 or SHA-1 for passwords), TLS verification disabled, hard-coded keys.

```python
# INSECURE: credential in source
API_KEY = "<literal key committed to the repository>"
# SECURE: from the environment or a secret store, failing closed
import os
api_key = os.environ.get("API_KEY")
if not api_key:
    raise RuntimeError("API_KEY is not configured")
```
Checklist: TLS for data in transit; authenticated encryption (AES-GCM, ChaCha20-Poly1305) at rest; adaptive password hashing (Argon2id, scrypt, bcrypt); secrets outside source; sensitive values masked in logs.

### A03 Injection (SQL, NoSQL, OS command, template)
Detect: string concatenation or formatting into queries, shell strings, templates; `exec`, `eval`, `shell=True`.

```python
# INSECURE: user input in a shell string
os.system("tar -czf " + filename + " /var/data")
# SECURE: argument list, no shell, user value after --
subprocess.run(["tar", "-czf", "--", filename, "/var/data"], check=True)
```
Checklist: parameterized queries only; no string building of queries, commands or templates; allowlist the variable parts; argument-list process APIs.

### A04 Insecure design
Detect: no threat model, missing controls by design, authentication or authorization added late. Fix at design time: threat model the feature (see the `threat-model` skill), use established libraries and patterns.

### A05 Security misconfiguration
Detect: debug mode in production, default credentials, verbose errors, missing security headers, exposed admin or diagnostic endpoints.
Fix: debug off in production builds, defaults changed, version banners hidden, headers set in the app or at the edge (CSP first; do not enable HSTS casually, it can lock users out).

### A06 Vulnerable and outdated components
Detect: old versions in manifests, unpatched frameworks, unmaintained packages. Fix: lockfiles committed, reproducible installs (`npm ci`), regular audits, unused dependencies removed. Deeper dependency work: `supply-chain-audit`.

### A07 Identification and authentication failures
Detect: weak password storage, no rate limiting on login, predictable session IDs or reset tokens, no second factor where it matters.
Fix: adaptive hashing, cryptographically random session IDs of at least 128 bits, rotate the session on login and privilege change, rate limit and lock out credential attempts.

### A08 Software and data integrity failures
Detect: unsigned updates, unverified downloads, native deserialization of untrusted data (pickle, Java `ObjectInputStream`, YAML full loaders).
Fix: verify signatures and checksums; JSON with schema validation instead of native serialization; allowlist classes where deserialization is unavoidable.

### A09 Security logging and monitoring failures
Detect: no logging of authentication events, access denials or configuration changes; secrets in logs; no alerting.
Fix: log security events with actor and resource, never secrets or full tokens; centralize; alert on anomalies.

### A10 Server-side request forgery
Detect: the server fetches a URL that input controls; no destination validation; internal ranges reachable.
Fix: see "Outbound requests" in [review-checklist.md](review-checklist.md#outbound-requests).

## Verification levels (OWASP ASVS)

| Area | Level 1 (basic) | Level 2 (standard) | Level 3 (advanced) |
|---|---|---|---|
| Authentication | password policy over TLS, brute-force protection | adaptive hashing, second factor for sensitive actions, rate-limited login | adaptive authentication, hardware-backed keys, step-up authentication |
| Access control | enforced policy, default deny, documented roles | object and property level checks, token validation per request | attribute or policy based control, full audit trail |
| Cryptography | strong ciphers at rest, TLS 1.2 or later, authenticated modes, secure key storage | key rotation, vetted libraries, CSPRNG, proper KDF | HSM, crypto agility, forward secrecy |
| Input and encoding | allowlist validation on the server, context-aware output encoding | parameterized queries, type and length checks | semantic validation, XXE and XML bomb protection |
| Sessions | random IDs of 128 bits or more, HttpOnly and Secure flags, expiry, logout invalidation | regenerate after authentication, idle and absolute timeouts | token binding, anomaly monitoring |

## API risks (OWASP API Security Top 10 2023)

### API1 Broken object level authorization (BOLA)
```javascript
// INSECURE: returns any order by id
app.get('/api/orders/:id', (req, res) => res.json(db.query('SELECT * FROM orders WHERE id = ?', [req.params.id])))
// SECURE: scope the query to the caller; same 404 whether missing or not yours
app.get('/api/orders/:id', (req, res) => {
  const order = db.query('SELECT * FROM orders WHERE id = ? AND user_id = ?', [req.params.id, req.user.id])
  if (!order) return res.status(404).json({ error: 'Not found' })
  res.json(order)
})
```
Expose random public identifiers (UUIDv4 or 128-bit random strings) instead of sequential IDs, and map them server-side. Encoding the real ID (base64 of `id:salt`) is reversible and does not help.

### API2 Broken authentication
```javascript
// INSECURE: decodes the token without verifying it
const claims = JSON.parse(Buffer.from(token.split('.')[1], 'base64'))
// SECURE: verify signature, pin the algorithm, check issuer, audience and expiry
const claims = jwt.verify(token, process.env.JWT_SECRET, {
  algorithms: ['HS256'], issuer: 'https://auth.acme.example', audience: 'acme-api',
})
```

### API3 Broken object property level authorization
Return and accept only the fields the caller's role allows; never `SELECT *` straight to the response, and never bind a request body straight onto a model (mass assignment).
```javascript
const READABLE = { user: ['id', 'name', 'email'], admin: ['id', 'name', 'email', 'role', 'last_login'] }
const pick = (obj, keys) => Object.fromEntries(keys.filter(k => k in obj).map(k => [k, obj[k]]))
res.json(pick(user, READABLE[req.user.role] || []))
```

### API4 Unrestricted resource consumption
Rate limit per user and per IP, cap request body size, cap page size and query cost, set timeouts.
```javascript
app.use(express.json({ limit: '1mb' }))
const limit = Math.min(parseInt(req.query.limit, 10) || 10, 100)
```

### API5 Broken function level authorization
Administrative functions need an explicit role or permission check on the server, enforced by middleware on the route, not by hiding the button.
```javascript
const requireRole = role => (req, res, next) => (req.user.role === role ? next() : res.status(403).json({ error: 'Forbidden' }))
app.delete('/api/users/:id', requireRole('admin'), deleteUser)
```

### Other API risks to check
- API6 unrestricted access to sensitive business flows: purchases, sign-ups, comments that bots can abuse need flow-level limits.
- API7 SSRF: as A10.
- API8 security misconfiguration: as A05, plus permissive CORS.
- API9 improper inventory: undocumented, old or debug API versions still exposed.
- API10 unsafe consumption of APIs: treat third-party API responses as untrusted input (validate, bound size, time out).

## Cross-reference

- Authentication: A07, API2, API5.
- Input validation: A03, API8.
- Cryptography: A02.
- Access control: A01, API1, API3, API5.
- Infrastructure: [containers-and-kubernetes.md](containers-and-kubernetes.md).
- AI and agents: [agent-and-llm-apps.md](agent-and-llm-apps.md).
