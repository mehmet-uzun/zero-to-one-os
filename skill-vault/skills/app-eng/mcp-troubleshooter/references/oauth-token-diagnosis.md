# OAuth token diagnosis

Run `scripts/mcp_oauth_probe.py` first when an OAuth server reports "not connected". It encodes this decision tree and prints only lengths, scope, expiry and HTTP status.

```
python3 scripts/mcp_oauth_probe.py --mcp-url https://mcp.acme.example/mcp \
    --access-env ACME_ACCESS_TOKEN --refresh-env ACME_REFRESH_TOKEN \
    --client-id <client id> [--token-endpoint URL]
```
The refresh step is the one non-read-only action: providers that rotate refresh tokens invalidate the old one, so pass `--out-file` (0600) or accept that a re-authorization may follow. Without a refresh token and client id the script stays strictly read-only.

Supply token values through environment variables loaded from the harness's token store by the user or a trusted wrapper; never on the command line, never echoed.

## Decision tree
1. Smoke-test the stored access token with an MCP `initialize` POST.
   - Works: **TOKEN_OK**. The server is fine. "Not connected" is client state: a tripped error breaker, stale config or cached failure. Try a reload first, a full restart if a live call still short-circuits.
2. Rejected (401, `invalid_token`): try one refresh grant, then smoke-test the new token.
   - Refresh answers 400 `invalid_grant` (wording varies: grant not found, token expired, invalid refresh token): **REFRESH_DEAD**. The refresh token is dead. There is no recovery from the host side; do not loop. Options: full re-authorization, or a static restricted key if the provider offers one.
   - Refresh succeeds and the new token works: **REFRESH_FIXED**. Persist the new token (atomic write, 0600) and restart the client. If the client's error breaker is already tripped, an on-disk refresh alone does not help: pair it with a restart. Auto-refresh runs inside the call path that the breaker short-circuits, which is a deadlock.
   - Refresh succeeds but the new token still gets `-32002` or "Session expired": **SESSION_REVOKED**. The provider revoked the underlying MCP session. Refresh re-mints credentials but cannot re-establish a revoked session; only a fresh authorization_code flow fixes it. For unattended hosts where this repeats, prefer a static restricted key (no session, no refresh, no expiry; grant least-privilege scopes).

## Details that change the verdict
- A healthy-looking token file (expiry far out, refresh token present) proves nothing; only the live `initialize` call does.
- Include the `resource` parameter (exact advertised URL, trailing slash included) in refresh as well; a mismatch yields audience or scope errors.
- CDNs may return 403 to a bare library user agent on metadata or token endpoints even though the real client works. The scripts send a common client user agent; a 403 from the scripts alone is not proof of a server problem.
- Intermittent revocation (works for days, then dies) is session revocation, not refresh-token expiry; do not conclude the token "timed out".
- Expired access token plus expired refresh token after a long idle period: same as REFRESH_DEAD.
- Check expiry before any write operation against an OAuth server: if already expired, refresh first and surface `invalid_grant` immediately rather than failing mid-task.
- Scope: what the token endpoint returned is authoritative, not what was requested.

## What to hand back to the user
- REFRESH_DEAD and SESSION_REVOKED: the exact re-authorization route (see `mcp-connection-auth`, headless OAuth reference when the host has no browser), and the static-key alternative if the provider has one.
- Never ask for tokens, codes or callback URLs in chat.
