# Reaching your own MCP server from other devices

Use when a server you run locally (knowledge base, notes, internal data) should be available to your other machines, desktop apps or cloud agents.

## Decision table

| Consumer | Path | Exposure |
|---|---|---|
| Same machine | loopback, stdio or `127.0.0.1` HTTP | none |
| Your own devices | private mesh VPN, or SSH tunnel to the server's loopback port | private network only |
| Cloud agent in a vendor cloud that cannot join your network | public HTTPS endpoint with OAuth or bearer auth and scoped grants | public: separate, explicit decision |

Default to private. Never offer public exposure first. Never bind to `0.0.0.0` to "make it work"; terminate TLS in the tunnel or proxy and forward to loopback.

## Procedure
1. **Detect state.** Is the server already running, and where does it bind? Is it already reachable by other means (reverse proxy, hosted)? If yes, do not add a second exposure; register clients against the existing endpoint.
2. **Preview, then consent.** Installing a VPN client, signing in, writing a proxy or serve config and creating a user service are host-state changes. Produce a dry-run plan (what will be installed, which port, which URL, how to undo) and get an explicit yes before applying. State plainly when a step makes the endpoint public and why this client needs it.
3. **Publish** by the chosen path. Prefer tools that print a plan and offer `--dry-run` and a remove command. Never "clean up" by resetting the whole network tool or logging out; remove only your own handler.
4. **Register one client per consumer**, least privilege: read-only grant for read use, write grant only on request. Never grant operator or admin rights to make a health check pass. Owner or admin authority is separate from an ordinary client token; an OAuth `admin` scope is not owner authority.
5. **Deliver credentials privately.** Secrets land in a 0600 file; the receipt shown in chat is redacted. Move the file to the client by a private channel, never by chat, commit or logged argv.
6. **Native OAuth or machine handoff.** Native OAuth: obtain the client's actual redirect URI and auth method from the client itself, register exactly that, let the client start authorization. A native setup export is not a machine handoff file; do not substitute one for the other. Machine handoff: a credentials file consumed by the client's connect command.
7. **Verify in two separate results.**
   - server side: health check passes and permitted calls work (for a writable grant, a harmless synthetic write, read-back and cleanup);
   - client side: the intended client lists the tools and one allowed call works. A passing server probe does not prove the client loaded its tools.
8. **Report** host state and one line per client: URL and reach (private or public), service state, grant profile, what is verified and what is pending.

## Embedded database note
A single-writer embedded database is locked by the running server. Provision and administer through the server's authenticated admin API, not a second process opening the same database.

## Local-only and containerized servers
- Server without auth: loopback only, no HTTP exposure.
- Containerized: mount exactly one folder, read-only when writes are not needed.
- Before adding any server, check bind address, filesystem scope and auth, and record the result in `mcp-registry.json`.
- A tunnel that dials out (no inbound port) is preferable to opening a port; the tunnel carries traffic but does not authenticate to the upstream, so the upstream still needs its own auth.

## Connecting your own backend
Make each request run as the caller's identity with row-level security, keep the admin client out of the tool context so bypassing it is an explicit design act, and return errors that carry a code and hint but no credentials, claims or stack traces.
