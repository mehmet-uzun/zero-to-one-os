# Durable workflows

A durable workflow engine persists every step of a long-running process and resumes it after crashes, deploys and multi-day waits. The rules below are engine-independent; one optional engine example closes the file.

## When to use and when not

| Use | Do not use |
|---|---|
| Multi-step processes across services and databases | Simple CRUD |
| Business processes with timers, reminders, escalations, human approval | Stateless request/response |
| Sagas that need durable compensation tracking | Pure data pipelines (use a pipeline orchestrator) |
| Entity lifecycles (cart, subscription, account) driven by signals | High-volume real-time stream processing |
| Infrastructure automation that must resume after failure | A single background job with retries |

## Workflow vs activity

```text
Does it touch an external system (network, database, file, clock, randomness)?  -> activity
Is it orchestration or decision logic?                                          -> workflow
```

| | Workflow code | Activity code |
|---|---|---|
| Purpose | Decide what happens next, hold state, wait | Do one external thing |
| Determinism | Required: same history must replay to the same decisions | Not required |
| I/O | Never directly | Yes |
| Retries | Not retried; it replays | Retried by policy |
| Duration | Hours to months | Seconds to minutes; heartbeat if longer |

## Determinism rules for workflow code

Forbidden in workflow code, because replay would diverge:

- system time (`now()`), random numbers, UUID generation from system randomness
- network calls, database queries, file I/O, environment reads
- threads, locks, native async primitives outside the engine's API
- mutable global or static state
- iterating unordered collections where order affects decisions

Use the engine's deterministic replacements (workflow time, workflow random, workflow sleep and timers) and move everything else into activities. Changing workflow code while executions are running requires versioning (below).

## Activity rules

- Idempotent: the engine may run an activity more than once (worker crash after completion, lost result). Pass an idempotency key derived from the workflow ID and step to external systems.
- Always set timeouts: start-to-close (one attempt), schedule-to-close (all attempts), and heartbeat timeout for long activities that report progress.
- Explicit retry policy: initial interval, backoff coefficient, maximum interval, maximum attempts. Some engines retry activities forever by default.
- Classify errors: validation failures, business-rule violations and "not found" are non-retryable; network and dependency errors are retryable.
- Respect payload limits (engines cap argument and result sizes, often around 2 MB); pass IDs or object-storage references for large data.

## Patterns

| Pattern | How |
|---|---|
| Saga | For each step: register the compensation, execute the activity; on failure run registered compensations in reverse (LIFO). Compensations are idempotent |
| Entity workflow | One workflow per entity ID, receives signals for changes, answers queries for state; continue-as-new periodically to bound history size |
| Fan-out / fan-in | Child workflows or parallel activities, then aggregate; keep each workflow bounded (for one million tasks: 1,000 children with 1,000 tasks each, not one workflow with a million) |
| Async callback / human in the loop | Send the request in an activity, wait for a signal with a timer; on timeout escalate or compensate |
| Polling | Prefer signals; if polling is unavoidable, poll inside an activity with heartbeat and backoff |

## Versioning running workflows

1. Gate new logic behind a version check (engine "patch" or "get version" API) so old histories replay the old branch.
2. Or route new executions to a new workflow type and let old ones drain.
3. Remove the old branch only after all executions that might replay it have completed, and after replay tests pass without it.

## Testing

| Test | Purpose |
|---|---|
| Time-skipping workflow tests | Timers and sleeps of days complete in milliseconds; assert behavior at deadlines |
| Activities mocked | Isolate workflow decisions; inject transient failures (retried until success) and non-retryable failures (handled branch taken) |
| Activity unit tests | Run the activity alone with a test environment; verify idempotency and heartbeat |
| Saga failure matrix | Fail each step in turn; assert compensations ran in reverse |
| Signals and queries | Send signals in tests; assert state via queries |
| Replay tests | Replay recorded production histories against the new code in CI before every deploy; a determinism error blocks the release |

Coverage target: every workflow branch and every activity error class. End-to-end tests against a real engine server are few and slow; most tests use the engine's in-process test environment.

## Operations

- Monitor workflow and activity failure rates, retry counts, schedule-to-start latency (worker capacity), and counts of open executions by type.
- Scale by adding workers per task queue; split task queues by workload type.
- Keep histories bounded with continue-as-new for long-lived entity workflows.

## Optional engine example (Temporal Python SDK)

```python
from datetime import timedelta
from temporalio import activity, workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ApplicationError

@activity.defn
async def charge_payment(order_id: str, idempotency_key: str) -> str:
    try:
        return await payments.charge(order_id, idempotency_key=idempotency_key)
    except PaymentDeclined as exc:
        raise ApplicationError(str(exc), non_retryable=True)

@workflow.defn
class OrderWorkflow:
    @workflow.run
    async def run(self, order_id: str) -> str:
        compensations = []
        try:
            compensations.append(("release_inventory", order_id))           # register before executing
            await workflow.execute_activity(reserve_inventory, order_id,
                                            start_to_close_timeout=timedelta(seconds=30))
            compensations.append(("refund_payment", order_id))
            await workflow.execute_activity(charge_payment, args=[order_id, f"{workflow.info().workflow_id}:charge"],
                                            start_to_close_timeout=timedelta(seconds=30),
                                            retry_policy=RetryPolicy(maximum_attempts=5))
            await workflow.sleep(timedelta(days=1))                         # deterministic timer
            return "completed"
        except Exception:
            for name, arg in reversed(compensations):
                await workflow.execute_activity(name, arg, start_to_close_timeout=timedelta(seconds=30))
            raise
```

Time-skipping test:

```python
import pytest
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

@pytest.mark.asyncio
async def test_order_workflow_completes():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(env.client, task_queue="test", workflows=[OrderWorkflow],
                          activities=[reserve_inventory, charge_payment]):
            result = await env.client.execute_workflow(OrderWorkflow.run, "order-1",
                                                       id="order-1", task_queue="test")
            assert result == "completed"                                    # the one-day sleep is skipped
```

Replay test: export histories of running and recent executions, load them in CI with the engine's replayer and the new workflow code, and fail the build on any non-determinism error.
