# Serverless patterns

Functions and serverless containers remove server management but move the hard parts into triggers, retries, concurrency and limits. Design for at-least-once delivery from the start.

## Triggers and delivery

| Trigger | Delivery | Retry behavior to plan for |
|---|---|---|
| HTTP (API gateway, function URL, serverless container) | synchronous | the client retries; make writes idempotent with an idempotency key |
| Queue | at least once, batch | message reappears after the visibility timeout; poison messages go to a dead-letter queue after N receives |
| Pub/sub push | at least once | redelivery with backoff until acknowledged or expired |
| Stream (log, change feed) | ordered per partition or shard | a failing record blocks its shard; use bisect-on-error or partial batch responses and an on-failure destination |
| Object storage events | at least once, unordered | duplicate and out-of-order events; read the object's current state rather than trusting the event payload |
| Schedule | at least once | overlapping runs when a run outlasts the interval; take a lock or make runs idempotent |

## Handler rules

1. **Idempotent.** Derive a key from the event (message ID, object key plus version, business ID) and record processed keys with a conditional write; a duplicate becomes a no-op.
2. **Timeouts in order.** Function timeout shorter than the queue visibility timeout (a common rule: visibility at least six times the function timeout for batch triggers) and shorter than the caller's timeout for synchronous calls; outbound call timeouts shorter than the function timeout.
3. **Bounded retries and a dead-letter destination** for every asynchronous trigger, with an alarm on its depth and a documented redrive procedure.
4. **Partial batch failures.** Report failed items individually where the platform supports it, so one bad message does not reprocess the whole batch.
5. **Initialize outside the handler.** Clients, configuration and connection pools are created once per instance and reused across invocations; secrets are fetched once and cached with a TTL.
6. **Stateless.** Local disk and memory are scratch space; state lives in managed storage.
7. **Small packages.** Fewer dependencies mean faster cold starts and a smaller attack surface.

## Concurrency and downstream protection

- Every function scales independently; a burst of events can open thousands of database connections. Set a maximum or reserved concurrency per function, and put a pooling proxy in front of relational databases.
- Respect downstream rate limits with queue-based buffering instead of synchronous fan-out.
- For serverless containers set maximum instances and per-instance concurrency explicitly; the defaults can be high.

## Cold starts

Measure before optimizing: look at the init duration in the platform's logs or traces for p95 and p99 requests.

| Lever | Effect | Cost |
|---|---|---|
| Smaller package, lazy imports | shorter init | none |
| More memory (CPU scales with it on several platforms) | faster init and execution | per-ms price rises |
| Lighter runtime or snapshot features where offered | shorter init for heavy runtimes | runtime constraints |
| Minimum instances or provisioned concurrency | no cold start for that capacity | paid while idle |
| Keep functions out of a private network unless they need it | avoids network attachment delays on some platforms | needs private endpoints for data access otherwise |

## Orchestration

- Chaining functions by having one call the next couples them, hides failures and doubles cost while the caller waits. Use a queue between steps or a workflow orchestrator.
- Workflow orchestrators handle retries, waits, parallel branches and compensation (saga) with visible state per execution; keep each step idempotent.
- Long-running or human-in-the-loop processes belong in a workflow with callback tokens, not in a function that sleeps.

## Observability and security

- Structured logs with request or message ID and trace context; one trace across trigger, function and downstream calls (see the telemetry instrumentation method).
- Alarms on errors, throttles, dead-letter depth, iterator age (streams) and duration near the timeout.
- One execution role per function with only the actions it calls on the specific resources; no shared "lambda-role" for everything.
- Environment variables are not a secret store; reference the secrets manager.

## When not to use serverless

- Sustained high, flat utilization: per-invocation pricing exceeds always-on containers or VMs.
- Work longer than the platform's maximum duration, or needing GPUs, large local disks or specific kernels.
- Long-lived connections (WebSockets held by the function, streaming consumers that must stay attached) unless the platform offers a managed connection service.
- Very latency-sensitive paths where cold starts cannot be absorbed and minimum instances are not affordable.
