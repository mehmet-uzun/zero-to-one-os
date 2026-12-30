# OAuth for a remote MCP server on a headless host

Problem: the client opens a one-shot listener on `127.0.0.1:<port>` and registers that as the redirect. When the harness runs on a server, container or bot, the user's browser resolves `127.0.0.1` to their own machine, so the code never arrives. Symptoms: auth never completes, the tool list stays empty with no error, a browser-open helper process is left defunct, the token directory is empty.

Do not conclude "OAuth is impossible on headless". Check where the harness and the browser run first.

## Escalation order
1. **Static token.** If the provider offers an API key or restricted key and the user accepts it, use a header (see the main skill). Simplest, no refresh cycle. If the user explicitly asked for OAuth, explain why native OAuth fails remotely before offering the key, and respect their choice.
2. **Built-in escape hatches** (interactive terminal to the host):
   - paste-back: authorize in the browser, let the redirect fail, paste the full address-bar URL (`?code=...&state=...`) into the harness prompt in a trusted shell, never into chat;
   - port-forward: `ssh -N -L <port>:127.0.0.1:<port> <user>@<host>` so the redirect reaches the remote listener.
3. **A web console of the deployment**, if it has one, driven from the user's own browser: the redirect lands in a context the console can capture.
4. **Manual flow** (no TTY, bot-only). Steps below.

## Rules for any remote or two-step flow
- Callback URLs, codes and tokens never enter chat or agent tool input. The operator pastes them into a trusted shell prompt on the host.
- Keep the same configuration context (config dir, client id, scopes, redirect URI) across both steps; reuse unexpired state only when it matches.
- "Callback received" is not "token stored". If the exchange fails behind a proxy, restart from the first step after the operator approves egress for the provider's endpoints. Do not bypass network policy or reuse failed or expired state.
- If the OS keyring is unavailable, switch to the tool's file backend and give the non-interactive runner its password through the environment, not argv.
- Build the authorize URL with a URL encoder; hand-typed URLs break on spaces and special characters.

## Manual flow
1. **Confirm remote.** No display variable plus an SSH or container indicator.
2. **Discover metadata (RFC 9728).**
   ```bash
   curl -sI https://mcp.acme.example | grep -i www-authenticate
   # Bearer resource_metadata="https://mcp.acme.example/.well-known/oauth-protected-resource"
   ```
   If no hint is returned, probe `/.well-known/oauth-protected-resource`, `/.well-known/oauth-authorization-server` and `/.well-known/openid-configuration`. Fetch the resource metadata for `authorization_servers`, then the server metadata for `authorization_endpoint`, `token_endpoint` and `registration_endpoint`. Some providers sit behind a CDN that rejects bare library user agents; send a common HTTP-client User-Agent.
3. **Dynamic client registration (RFC 7591)** when `registration_endpoint` exists: POST `client_name`, `redirect_uris` (a loopback URL; nothing needs to listen), `grant_types: [authorization_code, refresh_token]`, `response_types: [code]`, `token_endpoint_auth_method: none` (public PKCE client). Omit `scope` when `scopes_supported` is empty. Without DCR (some large providers): use a pre-registered OAuth app or a personal token.
4. **PKCE authorize URL.** `code_verifier` = 43 to 128 URL-safe characters; `code_challenge` = base64url(SHA-256(verifier)) without padding, method `S256`; random `state`; and `resource=<exact MCP URL as advertised, trailing slash included>` (RFC 8707) in both the authorize and token requests. Add `scope` only when the metadata lists scopes. Stash verifier and state in a 0600 file.
5. **The user approves.** The browser fails to load the loopback redirect (expected). The user copies the address-bar URL to the trusted shell.
6. **Exchange.** Parse `code` and `state`; **verify `state` equals the stash** (CSRF check, never skip); POST form-encoded `grant_type=authorization_code`, `code`, `redirect_uri`, `client_id`, `code_verifier`, `resource`. In the same code block, write the token response to its final file (0600, directory 0700). Store the scope the server actually returned. Delete the verifier stash.
7. **Smoke-test before asking for a reload.** POST an MCP `initialize` with `Authorization: Bearer ...`, `Accept: application/json, text/event-stream` and `MCP-Protocol-Version`. Expect HTTP 200 with `serverInfo`. This catches a wrong `resource`, wrong scope and CDN blocks. The `mcp-troubleshooter` scripts do this.
8. **Reload the harness**, then confirm the tools appear.

## Notes
- Public OAuth clients have no secret. Confidential clients (pre-registered app) add `client_secret` to the token request on top of PKCE, and the redirect URI is fixed by the app registration.
- A stdio proxy wrapper that does OAuth for the client has the same loopback problem when run remotely; it only helps when the client cannot speak remote HTTP at all.
- OAuth access tokens often also work as bearer tokens against the provider's public REST API when the scope was granted; check before suggesting a second key.
- Recurring `invalid_grant`, or "session expired" after a successful refresh: see `mcp-troubleshooter`.
