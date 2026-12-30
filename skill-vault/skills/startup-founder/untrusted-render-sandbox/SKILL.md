---
name: untrusted-render-sandbox
description: "Design or review a server that renders untrusted HTML or archives (PDF, screenshot, video export) in headless Chromium: egress lockdown, fail-closed startup, archive limits, admission control. Türkçe: güvenilmeyen HTML render, izolasyon, egress kilidi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Untrusted render sandbox

Threat-model and harden a service that takes user-supplied HTML, a ZIP of HTML and assets, or a generated document and renders it server-side in a headless browser (PDF, screenshot, thumbnail, video frame capture). The page is attacker-controlled code running next to your network.

## When to use

- Building or reviewing a "render this HTML to PDF / PNG / MP4" service, a preview or thumbnail worker, or an export pipeline that drives headless Chromium or a similar engine.
- A render worker shares a network with internal services and the question is what a hostile page could reach.
- Setting admission limits, archive limits or health endpoints for such a worker.

## When not to use

| The user wants | Use instead |
|---|---|
| General Dockerfile hardening, image size or CVE scan | `container-images` |
| Pod, Compose or cluster runtime policy (securityContext, NetworkPolicy, resources) | `container-orchestration` |
| Configuring the Claude Code Bash sandbox | `sandbox-configuration` |
| Controls for an LLM or agent application | `llm-app-security` |
| Whole-system STRIDE model with no render component | `threat-model` |
| Testing a running third-party site | `authorized-dynamic-testing` (needs written authorization) |

This skill is the render-specific layer: use it with the container skills, not instead of them.

## Core principle

The browser executes untrusted code, so assume it will try to reach everything it can route to: the app, the metadata endpoint, other containers, the internet. Remove the routes instead of trusting content filters. Filters (CSP, request interception, sanitizing) reduce the surface; the network boundary is what holds.

## Steps

1. Make the input self-contained. The submitted HTML or ZIP must carry every asset (fonts, scripts, images) so rendering needs zero outbound network. Serve it to the browser over loopback from the worker itself. If an asset cannot be bundled, reject the job rather than allow egress.
2. Lock egress at the network layer, default deny. Allow only loopback and replies on already-established connections; drop new outbound connections and DNS. Example for a container started with `NET_ADMIN`:
   ```
   iptables -A OUTPUT -o lo -j ACCEPT
   iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
   iptables -P OUTPUT DROP
   ```
   Apply the same default drop to IPv6 when present so v6 is not an escape.
3. Fail closed. If the lockdown is requested (default on) and cannot be installed (not root, no capability, no iptables, rule error), exit non-zero. Never start an unisolated worker that the health check still reports healthy. Allow an explicit, named opt-out variable and log a loud warning when it is used.
4. Drop privileges after setup. Install rules as root, then re-exec the render process as an unprivileged user (`setpriv --reuid=... --regid=... --init-groups`), and reset `HOME` and cache dirs before the drop so caches do not resolve to root paths.
5. Isolate the network. Put the worker on an internal-only network (no host or internet gateway) shared only with the caller. The caller reaches the worker; the worker cannot initiate back. See `references/topology.md`.
6. Bound the archive before expanding it: max compressed size enforced on real bytes before buffering, max entry count, max per-entry and total expanded size, max compression ratio per entry, reject path traversal and symlinks, extract off the event loop with a concurrency cap so admitted jobs cannot stack memory.
7. Admit work deliberately: bounded queue, per-identity and global caps, a hard per-job wall-clock deadline, a hard deadline for synchronous previews, and a TTL that deletes finished artifacts. Return machine-readable 429 reasons (`queue_full`, `per_identity_limit`, `capacity_busy`). Identity comes from a server-controlled header, never from a client form field, and forwarding headers are trusted only behind a proxy that overwrites them.
8. Expose a health endpoint that is aggregate only: whether the worker is accepting jobs, observed runtime versions, resource profile. No queue depths per client, no identities, no IPs.
9. Layer defense in depth for what the network boundary does not cover: inject a restrictive CSP, intercept and block requests where the engine allows, sanitize script and event handlers, and keep the browser's own sandbox on. State what remains open (top-level navigation, subresources inside framed SVG/XHTML) and that only the egress lockdown closes it.
10. Smoke-test the boundary end to end and record it (see Verification).

## Verification

- Inside the running container: loopback request succeeds; a new outbound connection to the caller, to another container and to a public IP all fail or time out. Example: `docker exec <ctr> sh -c 'wget -T 3 -qO- http://<app-host>:<port>/ || echo blocked'`.
- Start the container without `NET_ADMIN`: it exits non-zero with a fatal log line, it does not serve.
- Process list shows the render process running as the unprivileged user, not root.
- An archive with too many entries, a ratio above the cap, a traversal path and an oversized body each get a rejection, not a crash.
- Health output contains no per-client data.
- Anything not run is marked "not verified".

## Pitfalls

- Relying on CSP or URL filtering alone; top-level navigation cannot be blocked by CSP and a page can place the result in the output.
- Leaving the opt-out variable on in production, or defaulting to unisolated when the capability is missing.
- Per-identity limits when every caller shares one identity: a non-zero limit then throttles the whole deployment. Turn the guard off or fix identity first.
- Giving the worker a route back to the app on a shared network "so it can fetch assets".
- Running the browser as root or with `--no-sandbox` without compensating isolation.
- Publishing queue depth or identities on a health endpoint, which leaks who is rendering.
- Extracting the archive on the main event loop or without a memory ceiling.

## Requirements

Container runtime with `NET_ADMIN` for the iptables approach (or an equivalent network policy). No paid services. Where the capability cannot be granted, use a network policy or an external egress proxy that denies by default and document the change.

## References

- `references/topology.md`: compose-style topology, entrypoint pattern and default limits.
