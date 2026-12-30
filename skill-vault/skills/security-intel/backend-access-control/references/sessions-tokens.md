# Passwords, sessions, refresh tokens and OAuth flows

## Password storage

| Rule | Value |
|---|---|
| Algorithm | argon2id (OWASP floor: 19 MiB memory, 2 iterations, parallelism 1) or bcrypt cost 12 or more |
| Never | MD5, SHA-1, SHA-256 alone, custom schemes, reversible encryption |
| bcrypt limit | Input is truncated at 72 bytes; reject longer passwords or pre-hash consistently |
| Policy | Minimum length (12 or more), maximum length (for example 128), breached-password check; avoid forced composition rules |
| Upgrade | On successful login, re-hash if the stored hash uses old parameters |

Login handler shape (pseudocode, framework-neutral):

```text
user = users.find_by_email(normalize(email))
hash = user.password_hash if user else DUMMY_HASH      # same work either way
ok   = verify_password(password, hash)
if not user or not ok:
    audit("login_failed", email_hash, ip)              # no password, no raw email if avoidable
    return 401 {"error": {"code": "INVALID_CREDENTIALS"}}
if user.mfa_enabled: return step_up_challenge()
rotate_session_id_or_issue_tokens(user)
audit("login_succeeded", user.id, tenant_id)
```

Registration and password-reset requests always answer the same way ("if the account exists, we sent an email"), whether or not the email is known.

Password-reset and email-verification tokens: random 256-bit value, stored as a SHA-256 hash, single use, expire in 15 to 60 minutes, invalidated when the password changes. On password change, revoke all sessions and refresh tokens except the current one.

## Server-side sessions (browser apps)

| Setting | Value |
|---|---|
| Cookie flags | `HttpOnly; Secure; SameSite=Lax` (or `Strict`), `Path=/`, host-only (prefer the `__Host-` prefix) |
| Store | Shared store (database or in-memory key-value store), not process memory, so replicas and restarts keep sessions |
| Session ID | Random, at least 128 bits; regenerate on login and on privilege change (prevents session fixation) |
| Lifetime | Idle timeout (for example 30 min) plus absolute timeout (for example 12 to 24 h) |
| Logout | Delete the server record and clear the cookie |
| CSRF | For cookie auth, every state-changing request needs SameSite plus a CSRF token or a strict `Origin`/`Referer` check |

## Access and refresh tokens

- Access token: short-lived JWT (15 min or less) or opaque token checked against the store.
- Refresh token: opaque random value (256 bits) or JWT, delivered to browsers in an `HttpOnly; Secure; SameSite=Strict` cookie scoped to the refresh path, never in `localStorage`.
- Store refresh tokens hashed. High-entropy tokens only need SHA-256; slow password hashes are unnecessary and make lookup impossible.

### Rotation with reuse detection

```sql
CREATE TABLE refresh_tokens (
  id           uuid PRIMARY KEY,
  user_id      uuid NOT NULL REFERENCES users(id),
  family_id    uuid NOT NULL,              -- one family per login on one device
  token_hash   bytea NOT NULL UNIQUE,      -- sha256(token)
  expires_at   timestamptz NOT NULL,
  replaced_by  uuid NULL,                  -- set when rotated
  revoked_at   timestamptz NULL,
  created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON refresh_tokens (user_id);
CREATE INDEX ON refresh_tokens (family_id);
```

```text
POST /auth/refresh  (in one transaction, row locked FOR UPDATE)
  row = find by sha256(presented_token)
  if row is null or row.expires_at < now:          -> 401
  if row.revoked_at or row.replaced_by is not null: # reuse of an old token = theft signal
      revoke every token in row.family_id; audit("refresh_reuse", user_id)  -> 401
  new = insert(user_id, family_id = row.family_id, ...)
  update row set replaced_by = new.id
  return new access token + new refresh token (cookie)
```

A short grace window (a few seconds) for concurrent refreshes from the same client is acceptable; anything older is treated as reuse.

### Revocation strategies

| Need | Mechanism |
|---|---|
| Logout this device | Revoke the family of the presented refresh token |
| Logout everywhere, password change, account disabled | Revoke all rows for the user, or bump `users.token_version`; refresh checks the version embedded in the token |
| Kill an access token before `exp` | `jti` denylist in a shared store with TTL equal to the token's remaining lifetime; check it on sensitive endpoints or everywhere if the cost is acceptable |
| Signing key compromised | Remove the key from the JWKS, revoke all refresh tokens |

Access tokens remain valid until they expire unless you check a denylist or version, which is why their lifetime must stay short.

## OAuth 2.1 and OIDC flow selection

| Client | Flow |
|---|---|
| SPA, mobile, desktop (public clients) | Authorization code + PKCE with `S256` only |
| Server-rendered web app (confidential client) | Authorization code + PKCE + client secret or private-key JWT |
| Service to service | Client credentials (or mTLS-bound tokens) |
| Device without browser | Device authorization grant |
| Not allowed | Implicit grant, resource owner password credentials grant, PKCE `plain` |

Rules: exact redirect URI matching; `state` bound to the user's session and compared on callback; OIDC `nonce` checked in the ID token; ID token signature, `iss`, `aud`, `exp` verified before trusting any claim; tokens exchanged server-side and never placed in a redirect URL.

PKCE login and callback (TypeScript, framework-neutral session API):

```typescript
import crypto from "node:crypto";

function pkcePair() {
  const verifier = crypto.randomBytes(32).toString("base64url");
  const challenge = crypto.createHash("sha256").update(verifier).digest("base64url");
  return { verifier, challenge };
}

// GET /auth/login
const { verifier, challenge } = pkcePair();
const state = crypto.randomBytes(16).toString("base64url");
const nonce = crypto.randomBytes(16).toString("base64url");
session.set("oauth", { verifier, state, nonce });          // server-side session
redirect(`${AUTHORIZE_URL}?` + new URLSearchParams({
  response_type: "code", client_id: CLIENT_ID, redirect_uri: REDIRECT_URI,
  scope: "openid profile email", code_challenge: challenge,
  code_challenge_method: "S256", state, nonce,
}));

// GET /auth/callback?code=...&state=...
const saved = session.take("oauth");                        // read once, then delete
if (!saved || req.query.state !== saved.state) return reply(400, "invalid_state");
const tokens = await exchangeCode({ code: req.query.code, code_verifier: saved.verifier });
const idClaims = await verifyIdToken(tokens.id_token, { audience: CLIENT_ID, nonce: saved.nonce }); // signature + iss + aud + exp + nonce
await establishSession(idClaims.sub);                       // regenerate session ID
```

## Step-up and MFA

Require a fresh authentication (recent `auth_time`) or a second factor before sensitive operations: changing email or password, adding payment methods, exporting data, granting admin roles. Store MFA secrets encrypted; provide single-use recovery codes stored hashed.

## Security event log

Log: login success and failure, MFA failure, password change and reset, refresh-token reuse, permission denial, admin and cross-tenant access, role grants. Include timestamp, user ID, tenant ID, IP, user agent and correlation ID. Exclude passwords, tokens, session IDs, full JWTs and secrets.
