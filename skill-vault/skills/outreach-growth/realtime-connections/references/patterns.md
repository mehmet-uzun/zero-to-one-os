# Realtime patterns (language independent)

Pseudocode for the steps in the SKILL. Map each sketch to the library in the repo; keep the invariants in the comments.

## Close codes

| Code | Meaning | Client reaction |
|---|---|---|
| 1000 | Normal closure | Do not reconnect unless the app wants to |
| 1001 | Going away (server shutdown, page leaving) | Reconnect with jitter |
| 1008 | Policy violation (rate limit, bad origin) | Back off longer; surface an error |
| 1009 | Message too big | Fix the sender; do not resend the same message |
| 1011 | Internal error | Reconnect with backoff |
| 4001 | Application: unauthenticated or token expired | Refresh credentials, then reconnect |
| 4003 | Application: forbidden | Do not reconnect to that scope |

Codes 4000 to 4999 are free for application use; document the ones the app sends.

## Connection handler

```text
onUpgrade(request):
  if request.origin not in ALLOWED_ORIGINS: reject(403)
  principal = verifySessionCookieOrTicket(request)          # before accepting
  if principal is null: reject(401)
  if activeConnections(principal.userId) >= 5: reject(429)
  conn = accept(request, maxMessageBytes = 64 KiB)
  conn.principal = principal
  conn.outbox = Outbox(conn, capBytes = 1 MiB)
  conn.limiter = TokenBucket(ratePerSecond = 100)
  join(conn, "user:" + principal.userId)
  startHeartbeat(conn, every = 25 s, pongTimeout = 5 s, maxMissed = 2)

onMessage(conn, raw):
  if not conn.limiter.take(): conn.close(1008, "rate limit"); return
  msg = parseJson(raw) or reply(conn, error("BAD_MESSAGE")) and return
  if not validate(SCHEMAS[msg.type], msg): reply(conn, error("BAD_MESSAGE", msg.id)); return
  if not authorize(conn.principal, msg): reply(conn, error("FORBIDDEN", msg.id)); return
  dispatch(msg.type, conn, msg)          # heavy work goes to a worker, not this loop

onClose(conn, code) / onError(conn) / onHeartbeatTimeout(conn):
  leaveAllRooms(conn)                    # every exit path
  stopHeartbeat(conn)
  conn.outbox.discard()
  metrics.disconnects.inc(code)
```

## Outbound writer: one write in flight

```text
class Outbox:
  queue = []; inFlight = false; queuedBytes = 0

  send(message, bestEffort = false):
    if queuedBytes + size(message) > capBytes:
      if bestEffort: metrics.dropped.inc(); return
      conn.close(1008, "slow consumer"); return
    queue.append(message); queuedBytes += size(message)
    if not inFlight: writeNext()

  writeNext():
    if queue is empty: inFlight = false; return
    inFlight = true
    message = queue.popFront()            # the buffer stays owned until the write completes
    conn.writeAsync(message, onDone = (err) ->
      queuedBytes -= size(message)
      if err and not err.isCancelled: conn.close(1011)
      else: writeNext())
```

The connection object must stay alive while `writeAsync` is pending (hold a reference in the callback).

## Broadcast with a snapshot

```text
broadcast(room, message, exclude = null):
  lock(room.members):
    members = copy(room.members)          # snapshot under the lock
  for conn in members:                     # send outside the lock
    if conn != exclude and conn.isOpen: conn.outbox.send(message)

largeBroadcast(room, message):             # very large rooms
  for batch in chunks(snapshot(room), size = 1000):
    runWithConcurrency(batch, limit = 32, fn = conn -> conn.outbox.send(message))
```

Across instances, `broadcast` publishes to the shared pub/sub channel `room:<id>`; every instance subscribes and runs the local broadcast for its own members.

## SSE endpoint

```text
GET /events (authenticated)
  set headers:
    Content-Type: text/event-stream
    Cache-Control: no-cache
    X-Accel-Buffering: no                  # disable proxy buffering where applicable
  lastId = request.header("Last-Event-ID")
  for event in store.eventsAfter(principal, lastId): write(event)    # replay missed events
  subscription = pubsub.subscribe("user:" + principal.userId, event -> write(event))
  heartbeat = every(20 s, () -> rawWrite(":hb\n\n"))
  onClientDisconnect: heartbeat.stop(); subscription.unsubscribe()

write(event):
  rawWrite("id: " + event.seq + "\n")
  rawWrite("event: " + event.type + "\n")
  rawWrite("data: " + toJson(event.payload) + "\n\n")
```

Send `retry: <ms>` once to tune the browser's reconnect delay.

## Reconnecting client

```text
state = "disconnected"; attempt = 0; lastSeq = loadLastSeq()

connect():
  state = (attempt == 0) ? "connecting" : "reconnecting"
  ws = open(URL)
  ws.onOpen = () ->
    state = "connected"
    healthyTimer = after(30 s, () -> attempt = 0)        # reset only after a stable period
    ws.send({type: "resume", afterSeq: lastSeq})
    flush(pendingMustDeliver)                          # resend unacked messages, same IDs
  ws.onClose = (code) ->
    state = "disconnected"; cancel(healthyTimer)
    if code in [4001]: refreshCredentials().then(scheduleReconnect); return
    if code in [1000, 4003, 1009]: return
    scheduleReconnect()

scheduleReconnect():
  delay = min(30000, BASE_MS * 2 ** attempt + random(0, 1000))
  attempt += 1
  after(delay, connect)

send(message):
  message.id = message.id or uuid()                    # idempotency key for server-side dedupe
  if mustDeliver(message): pendingMustDeliver[message.id] = message
  if state == "connected": ws.send(message) else: queueOrReject(message)

onAck(id): delete pendingMustDeliver[id]
```

## Sequence and ack receiver

```text
expected = lastSeq + 1; buffer = sortedMap()

onServerMessage(msg):
  if msg.seq < expected: return                        # duplicate, already applied
  buffer[msg.seq] = msg
  while expected in buffer:
    apply(buffer.pop(expected)); lastSeq = expected; expected += 1
  if buffer not empty and gapOlderThan(2 s):
    ws.send({type: "resend", fromSeq: expected, toSeq: buffer.firstKey() - 1})
    # if the server can no longer replay: fetch a snapshot over HTTP, set lastSeq from it, clear buffer
```

## Raw socket servers (no WebSocket library)

- Frame messages explicitly: read the full length prefix, then the full body (composed or exact reads), never assume one read returns one message.
- Distinguish a cancelled operation (timer re-armed, socket closing) from a real error before deciding to disconnect.
- Set address reuse on the listening socket so restarts do not fail with "address in use"; on shutdown close the listener first, then drain sessions.
