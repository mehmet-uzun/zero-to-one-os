# JWT signing and verification

JWTs (RFC 7519, signed as JWS per RFC 7515) are signed, not encrypted: anyone holding the token can read the payload. Follow RFC 8725 (JWT best current practices).

## Algorithm choice

| Situation | Algorithm | Key |
|---|---|---|
| One service signs and verifies | HS256 | Random secret, at least 256 bits, from a secret store |
| Many services or third parties verify | ES256 or EdDSA (Ed25519) | Private key only on the issuer; public keys in a JWKS |
| Ecosystem requires RSA | RS256 or PS256 | RSA 2048 bits or more |
| Never | `none`, or any algorithm you did not configure | - |

With HS256 every verifier holds the signing secret, so any verifier can mint tokens. Use asymmetric keys as soon as more than one service verifies.

## Verification order

1. Extract the token from `Authorization: Bearer <token>` (or the auth cookie). Missing or malformed header: 401.
2. Decode the header without trusting it. Reject if `alg` is not in the server-side allowlist for this issuer (this kills `none` and algorithm confusion).
3. Pick the key from your own configuration or cached JWKS by `kid`. Ignore `jku`, `jwk`, `x5u`, `x5c` headers; never fetch keys from a URL the token names. Never use `kid` as a file path or SQL fragment.
4. Verify the signature with that key and that algorithm only.
5. Validate claims: `exp` (required), `nbf` if present, `iss` equals the expected issuer, `aud` contains this API, `sub` present. Allow at most 30 to 60 s leeway.
6. Check the token type: an access-token endpoint must reject refresh and ID tokens (distinct `aud`, `typ` header such as `at+jwt`, or separate keys).
7. Optional per request: `jti` against a short-lived denylist, or a `token_version` claim against the user's current version for sensitive operations.
8. Map claims to a principal (user ID, tenant ID, scopes). Authorization happens afterwards; a valid token proves identity, not permission.

## Claims

| Claim | Required | Notes |
|---|---|---|
| `iss` | yes | Exact string match |
| `sub` | yes | Stable user or client ID, never an email that can change |
| `aud` | yes | This API's identifier |
| `exp` | yes | Access: 15 min or less. Refresh: 7 to 30 days with rotation |
| `iat` | yes | Issue time; useful for "revoke everything issued before T" |
| `nbf` | optional | Not-before |
| `jti` | when revoking | Unique ID for denylist or replay detection |
| tenant, scopes | as needed | Keep small; re-check tenant membership server-side on sensitive actions |

Never put passwords, secrets, card data or unnecessary personal data in claims.

## Attacks and mitigations

| Attack | How it works | Mitigation |
|---|---|---|
| `alg=none` | Unsigned token, verifier skips signature | Algorithm allowlist; libraries must be called with an explicit `algorithms` list |
| Algorithm confusion | RS256 key published; attacker signs HS256 using the public key bytes as HMAC secret | Allowlist per issuer; never accept HS* where RS*/ES* is expected |
| Key injection (`jwk`, `jku`, `x5u`) | Token carries or points to the attacker's key | Ignore these headers; keys come only from your config or pinned JWKS URL |
| `kid` injection | `kid: ../../dev/null` or SQL in `kid` selects an empty or attacker-known key | Treat `kid` as an opaque lookup key into an in-memory map |
| Weak HMAC secret | Offline brute force | 256-bit random secret from a secret store |
| Replay | Stolen token reused | Short `exp`, TLS only, `jti` denylist for high-risk actions, sender-constrained tokens where available |
| Token type confusion | Refresh or ID token used as access token | Distinct `aud`/`typ`/keys per token type |
| Signature stripping or payload tampering | Header and payload changed, signature removed or kept | Always verify; never call a decode-only function on untrusted input |

## Library calls

Python (PyJWT):

```python
import jwt

claims = jwt.decode(
    token,
    public_key,                      # from config or JWKS by kid
    algorithms=["ES256"],            # pinned, never from the token
    issuer="https://auth.acme.test",
    audience="acme-api",
    options={"require": ["exp", "iat", "iss", "aud", "sub"]},
    leeway=30,
)
```

TypeScript (`jose`):

```typescript
import { createRemoteJWKSet, jwtVerify } from "jose";

const JWKS = createRemoteJWKSet(new URL(process.env.JWKS_URL!)); // pinned URL, cached
const { payload } = await jwtVerify(token, JWKS, {
  issuer: process.env.JWT_ISSUER,
  audience: process.env.JWT_AUDIENCE,
  algorithms: ["ES256"],
  requiredClaims: ["sub", "exp", "iat"],
  clockTolerance: "30s",
});
```

Middleware shape: missing header or any verification error returns 401 with a generic body (`{"error": {"code": "UNAUTHORIZED"}}`); do not echo the library's error text to the client, log it server-side.

## Key rotation (JWKS)

1. Generate the new key pair; give it a new `kid`.
2. Publish it in `/.well-known/jwks.json` next to the current key. Wait until verifiers' JWKS cache TTL has passed.
3. Start signing with the new key.
4. Keep the old public key published until the longest-lived token signed with it has expired (refresh-token lifetime if refresh tokens are JWTs).
5. Remove the old key. On key compromise, skip the waiting: remove immediately and revoke all refresh tokens.

## Negative test pattern

Prove the verifier rejects attacks, with a positive control so the test cannot pass because the route is simply broken:

| Case | Token | Expect |
|---|---|---|
| valid | Correct key, claims, algorithm | accept |
| alg_none, alg_none_mixed_case | `{"alg":"none"}` / `"nOnE"`, empty signature | reject |
| signature_stripped | Valid header and payload, no signature | reject |
| payload_tampered | Payload changed, original signature | reject |
| expired, not_yet_valid | `exp` in the past beyond leeway / `nbf` in the future | reject |
| wrong_issuer, wrong_audience, missing_exp | Claim wrong or absent | reject |
| wrong_key | Same algorithm, attacker key | reject |
| embedded_jwk, jku_header | Attacker key in or referenced by header | reject |
| alg_confusion_hs256 | HS256 signed with your public key bytes | reject (asymmetric setups) |
| kid_path_traversal | `kid: ../../../../dev/null`, HS256 with empty key | reject |

`scripts/jwt_negative_tests.py selftest` runs this matrix against a strict reference verifier for HS256, RS256, ES256 and EdDSA. `fixtures` signs the same matrix with your test key and writes `{name, expect, token}` cases to JSON; generate it at test setup (tokens expire) and assert, for each case, that your API answers 401 for `reject` and 2xx for `accept`.
