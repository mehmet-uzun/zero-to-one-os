# Secret detection patterns

Scan the input against these before any cleaning, copying or pasting. `scripts/paste_clean.py` implements all of them (it scans the ANSI-stripped text so color codes cannot split a key). If any match, **stop** and ask the user before proceeding.

When reporting a hit, **mask the value**: show only the first 4 and last 4 characters (`sk-1...wxyz`). For values shorter than 16 characters show only the first 2 and the length; under 8 characters show nothing. Never echo the unmasked value in chat, in a command line or in a file.

> "Spotted what looks like an API secret key: `sk-1...wxyz`. Continue, redact (replace with `[REDACTED]`), or abort?"

## High confidence (always treat as secret)

| Kind | Pattern | Notes |
|---|---|---|
| Cloud access key id | `(AKIA\|ASIA)[0-9A-Z]{16}` | `ASIA` = temporary credentials |
| Cloud secret access key | 40-char base64-like string (mixed case and digits, not pure hex) within about 3 lines of "aws" or "secret" | Context plus shape; pure hex is a commit SHA |
| Code-host token | `gh[pousr]_[A-Za-z0-9]{36,}` | Personal, OAuth, user-to-server, server, refresh |
| Code-host fine-grained token | `github_pat_[A-Za-z0-9_]{60,}` | |
| LLM API key | `sk-ant-[A-Za-z0-9_-]{20,}` | Checked before the generic `sk-` rule |
| API secret key | `sk-[A-Za-z0-9_-]{20,}` (optionally `sk-proj-`, `sk-svcacct-`, `sk-admin-`), not `sk-ant-` | |
| Payment API key | `(sk\|rk)_(live\|test)_[A-Za-z0-9]{24,}`, `pk_live_...` | Live keys especially; `pk_test_` is public, see guards |
| Chat token | `xox[abposr]-[A-Za-z0-9-]{10,}` | Bot, user, app, refresh tokens |
| Chat incoming-webhook URL | `https://hooks.slack.com/services/[A-Za-z0-9/_-]+` | Anyone with the URL can post |
| Bot token | `[MN][A-Za-z0-9]{23,25}\.[\w-]{6}\.[\w-]{27,}` | Three dot-separated parts |
| Cloud API key | `AIza[0-9A-Za-z_-]{35}` | |
| Integration secret | `secret_[A-Za-z0-9]{43}` | |
| Issue-tracker API key | `lin_api_[A-Za-z0-9]{40,}` | |
| Hosting token | `vrcl_[A-Za-z0-9_-]{20,}` | |
| Bearer token (in a header) | `Bearer [A-Za-z0-9_.~+/=-]{20,}` | Only the token part is redacted |
| JWT | `eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+` | Three base64url parts; may carry session rights |
| Private key block | `-----BEGIN ([A-Z0-9]+ )*PRIVATE KEY( BLOCK)?-----` through the matching END line | RSA, EC, OpenSSH, PGP, PKCS#8; the whole block is redacted, an unterminated block runs to the end of the text |
| Database or broker URL with password | `(postgres(ql)?\|mysql\|mariadb\|mongodb(+srv)?\|redis\|amqps?)://user:pass@host` | Only the password part is redacted |

## Medium confidence (flag and ask)

| Kind | Pattern | Notes |
|---|---|---|
| `.env`-style line | `NAME=value` or `name: value` where the name contains key, token, secret, password, pass, pwd, auth, credential(s) or private (as a word: `API_KEY`, `apiKey`, not `keyboard` or `author`) and the value has 6+ characters | Placeholders (`changeme`, `<...>`, `${VAR}`, `xxx`, `your-...`, `example`, booleans) are ignored |
| High-entropy `.env` value | value of 20+ characters, mixed case and digits, Shannon entropy ≥ 3.5, not a path or URL | Any variable name |
| Generic key or token | 20+ character run, mixed case and digits, entropy ≥ 3.5, on a line with a secret word (key, token, secret, password, api, auth, bearer, credential) | Context-aware |

## Low confidence (only with context)

| Kind | Pattern | Notes |
|---|---|---|
| UUID | standard 8-4-4-4-12 hex | Usually an id; flag only when the line labels it as a key, token or secret |
| Hex string | 32+ hex characters | Could be a hash (safe) or a token; flag only with a secret word on the line |

## False-positive guards

Do not flag:
- Publishable test keys clearly labeled as test: `pk_test_...` (but still flag `sk_test_...`).
- Commit SHAs and other hashes on lines that say commit, sha, hash, checksum, digest, revision or etag.
- Package-lock integrity values (`sha512-...`, `sha256-...`).
- Public certificate fingerprints (colon-separated hex) in plain context.
- Paths and URLs without embedded credentials.

## Action on match

1. **Stop immediately**: print nothing of the content, copy nothing to the clipboard (the script exits 2 with only the masked report on stderr).
2. **Mask** each matched value as above and give its line number and kind.
3. **Ask** the user: continue / redact / abort.
4. **Redact**: re-run with `--redact`; each matched value (or only its secret part) becomes `[REDACTED]`.
5. **Continue**: only on an explicit "continue"; re-run with `--allow-secrets`.
6. **Abort**, or no clear answer: stop without copying anything. Default is abort.

Always err on the side of asking. A false positive is annoying; a leaked key is worse. If the secret already left the machine (pasted, committed, posted), say that it must be rotated.
