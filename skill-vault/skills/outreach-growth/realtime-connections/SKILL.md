---
name: realtime-connections
description: "Use when building or reviewing WebSocket or SSE channels: handshake auth, heartbeat, reconnect, message ordering and acks, backpressure, rooms and fan-out across instances. TR: gerçek zamanlı kanal, canlı güncelleme, yeniden bağlanma, oda yayını, ölçekleme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Realtime Connections

Build WebSocket and SSE channels that authenticate at the handshake, detect dead peers, reconnect without losing or duplicating messages, apply backpressure, and fan out across instances, and prove each property with a test.

## When to use

- Adding live updates, notifications, chat, presence, progress streams or collaborative features.
- Writing or reviewing WebSocket or SSE server or client code, in any language or library.
- Scaling a realtime service beyond one instance, or putting it behind a load balancer or proxy.
- Diagnosing dropped, duplicated or out-of-order messages, reconnect storms, or memory growth from slow consumers.

## When not to use

- GraphQL subscription schema and resolvers: use `graphql-api` (the transport rules here still apply underneath).
- Service-to-service events, queues, outbox or workers: use `async-jobs-events`.
- Documenting the message contract for other teams: AsyncAPI via `api-contract-design`.
- Receiving third-party webhooks: use `external-api-integration`.
- Updates every minute or slower with no push requirement: plain HTTP polling with caching is simpler.

## Steps

1. **Discover the current setup.** Find the realtime library, message type definitions, auth mechanism, pub/sub backend, and the load balancer or proxy settings that matter: idle timeouts, upgrade headers, sticky sessions, response buffering. Follow the repo's existing patterns.
2. **Choose the transport.**

   | Need | Transport |
   |---|---|
   | Server to client only: notifications, feeds, progress, read-only streams | SSE: plain HTTP, built-in reconnect with `Last-Event-ID`, passes proxies |
   | Bidirectional, low latency: chat, collaborative editing, games, presence | WebSocket |
   | Proxies block both | Long polling as a fallback only |

   Choose a framework with rooms, acknowledgements, reconnection and transport fallback for application features; a raw WebSocket library when overhead and control matter more.
3. **Define the message contract.** One envelope for every message: `{type, id, seq, ts, payload}` plus a version. Event names are constants in a shared module (`"message:send"`, `"presence:update"`), never string literals scattered through handlers. One schema per `type`. Validate every incoming message against its schema; drop malformed ones with an error reply, never crash the connection handler. Enforce a maximum message size (for example 64 KiB) and close with 1009 when exceeded. Send file chunks and media as binary frames with a small typed header, not base64 inside JSON; large files go over HTTP upload or a signed URL, with only the reference sent on the channel.
4. **Authenticate during the handshake.** Verify credentials before accepting the upgrade or in connection middleware; reject with 401 at the upgrade or close code 4001. Browsers cannot set an `Authorization` header on WebSocket: use a session cookie together with a strict `Origin` allowlist (prevents cross-site WebSocket hijacking), or a short-lived single-use ticket fetched over authenticated HTTP. Do not put long-lived tokens in the URL; proxies and logs record it. If auth must be the first message, give it a short deadline (about 5 s) and process nothing else before it succeeds. Authorize every room join and every publish, and handle token expiry on long-lived connections (re-auth message or close with 4001). Limit concurrent connections per user (for example 5). WSS and HTTPS only.
5. **Keep liveness explicit.** Ping every 25 s with a 5 s pong timeout and close after two consecutive missed heartbeats. For SSE send a comment line (`:hb`) every 15 to 30 s. Keep the interval below the shortest idle timeout of every proxy and load balancer on the path. On shutdown: stop accepting, send close 1001 (WebSocket) or end the stream (SSE), drain in-flight sends, then exit.
6. **Reconnect on the client.** Track state `connecting`, `connected`, `reconnecting`, `disconnected` and show it in the UI. Back off with jitter: `delay = min(30 s, base * 2^attempt + random(0, 1000 ms))`; reset `attempt` after a connection stays healthy. On reconnect, re-authenticate, re-subscribe, and resume from the last processed `seq` (WebSocket) or `Last-Event-ID` (SSE); if the server cannot replay that far, fetch a fresh snapshot over HTTP and continue. Do not retry auth failures (4001, 4003) blindly: refresh credentials first. Queue or reject sends while not `connected`.
7. **Decide delivery semantics per message type.**
   - Best effort (typing, cursor position, presence pulses): drop under pressure, no ack.
   - Must deliver (chat messages, state changes): the sender attaches a client-generated message ID; the server deduplicates retries by it, persists before broadcasting, and acks with the ID; each channel has a monotonically increasing `seq`; receivers buffer out-of-order messages and request retransmission for gaps. "Exactly once" for the user means at-least-once delivery plus deduplication.
8. **Serialize writes and apply backpressure.** One writer per connection: an outbound queue plus an in-flight flag so at most one write is in progress. An event loop, actor or strand serializes handler execution, not multi-step writes; two overlapping writes can interleave bytes. Buffers live until their write completes and the connection object outlives its pending handlers. Check that the transport is writable before sending and queue during transport upgrades. Cap the per-connection send buffer (for example 1 MB): drop best-effort messages first, then disconnect the slow consumer. Rate-limit inbound messages per connection (for example 100/s for chat, 10/s for request-style operations). Never run blocking or CPU-heavy work on the connection's event loop; hand it off.
9. **Manage rooms and fan-out.** Name rooms by scope (`user:<id>`, `room:<id>`); separate concerns into namespaces with their own middleware. Remove the connection from every room on every exit path: close, error, heartbeat timeout. To broadcast, take a snapshot of the member set under the lock and send outside it, so joins and leaves during a broadcast cannot corrupt the iteration. Very large rooms (100k members) are sent in batches with bounded concurrency.
10. **Fan out across instances.** With more than one instance, publish through a shared pub/sub backend (Redis pub/sub, NATS, or the library's adapter) so a message published on instance 1 reaches clients on instance 2. Use sticky sessions when the library's polling fallback or upgrade sequence needs them. For targeted delivery, keep a user-to-instance mapping in a shared store or have each instance subscribe to per-user channels. Pub/sub is fire-and-forget: must-deliver messages need the durable store and the `seq` resume path from Steps 6 and 7.
11. **Secure the payloads.** Sanitize or encode user-generated content before broadcasting; XSS travels over WebSocket too. Enforce size and rate limits, per-user connection caps and authorization per join and publish.
12. **Instrument.** Metrics: active connections per instance, connects and disconnects by close code, reconnect rate, messages in and out per second, send-buffer high-water mark, dropped messages, publish-to-deliver latency, auth failures. Log connection ID, user ID and close code; never message payloads with personal data.

Language-independent sketches for each step: [references/patterns.md](references/patterns.md).

## Verification

Each item needs a test or a recorded run, not a code reading:

- **Auth:** valid, invalid and expired credentials and a foreign `Origin`; rejected connections receive no data.
- **Liveness:** a peer that stops answering pings is closed after two missed heartbeats; a server shutdown sends 1001 and clients reconnect with jitter rather than all at once.
- **Reconnect and resume:** drop the network (`tc netem` on Linux, a fault-injecting proxy, or browser devtools offline mode), restore it, and compare sequence numbers: no gaps, no duplicates.
- **Ordering and dedupe:** feed duplicated and reordered messages; the receiver's output is ordered and unique.
- **Backpressure:** a client that stops reading is disconnected at the buffer cap and server memory stays bounded.
- **Cross-instance delivery:** two instances behind the load balancer, client A on one and client B on the other; A's message reaches B.
- **Cleanup:** after disconnects, room membership and connection counts return to baseline.
- **Load:** a WebSocket or SSE load test (k6, artillery) at the target concurrency; record p95 publish-to-deliver latency and error rate.

## Pitfalls

- **Token in the query string** ends up in proxy and access logs.
- **Cookie auth without an `Origin` check** allows cross-site WebSocket hijacking.
- **Assuming the event loop or strand serializes writes**: overlapping writes interleave frames.
- **Buffers or connection objects freed before their async operation completes**: corrupted frames or crashes.
- **Treating a cancelled wait as an error**: re-arming an idle timer cancels the pending wait; that is the signal to keep waiting, not to disconnect.
- **Assuming one read is one message** on raw streams: frame with full, length-prefixed or delimited reads.
- **Iterating the live connection set while others join or leave**: snapshot under the lock first.
- **Missing cleanup on error paths**: leaked memory and ghost presence.
- **In-memory rooms with several instances**: users on other instances never receive messages.
- **Reconnect storms after a deploy**: no jitter means every client returns in the same second.
- **Heartbeat longer than a proxy's idle timeout**: idle connections die silently, often at 60 s.
- **SSE behind buffering proxies or compression**: events arrive in bursts; disable response buffering for the stream (for example `X-Accel-Buffering: no` on nginx). Over HTTP/1.1 browsers allow about six connections per origin, so serve SSE over HTTP/2.
- **Promising exactly-once** without client message IDs and server-side deduplication.

## Requirements

- No dependency is mandatory. Optional: a shared pub/sub backend for multi-instance delivery, a durable store for must-deliver history, a load-testing tool with WebSocket or SSE support, and a network fault injector for reconnect tests.

## References

- [references/patterns.md](references/patterns.md): connection handler, outbound writer, broadcast snapshot, SSE endpoint, reconnecting client, sequence and ack receiver, close codes.
