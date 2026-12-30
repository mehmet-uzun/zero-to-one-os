# Sagas: distributed transactions without two-phase commit

A saga is a sequence of local transactions, each with a compensating action that semantically undoes it. Use it when a business transaction spans services or databases that cannot share one ACID transaction.

## Orchestration or choreography

| | Orchestration | Choreography |
|---|---|---|
| Control | Central orchestrator sends commands, tracks state | Each service reacts to the previous service's event |
| Visibility | One place shows where every saga is | Reconstruct from events across services |
| Coupling | Orchestrator knows all participants | Services know only events |
| Choose when | More than three steps, retries and timeouts matter, debugging matters | Two or three steps, independent teams, simple flow |

## States

| State | Meaning |
|---|---|
| `started` | Created, first command being sent |
| `pending` | Waiting for a participant reply |
| `compensating` | A step failed or timed out; undoing completed steps |
| `completed` | All steps succeeded |
| `failed` | Compensation finished; outcome published |
| `stuck` (derived) | `pending` or `compensating` longer than the threshold; pages someone |

## Compensation rules

| Situation | Handling |
|---|---|
| Step never started | Nothing to compensate |
| Step completed | Run its compensation |
| Step failed cleanly (reported failure, no effect) | Nothing to compensate for this step |
| Step timed out or partially executed (outcome unknown) | Run its compensation; it must succeed when there is nothing to undo |
| Compensation itself fails | Retry with backoff, then dead-letter, then alert for manual action |
| Resource to undo no longer exists | Treat as success (idempotent) |

Register the compensation before executing the step, so an unknown outcome is still covered. Compensations run in strict reverse order of completion. Some actions cannot be undone (an email was sent); compensate semantically (send a correction) and put irreversible steps last.

## Orchestrator rules

1. Persist saga state and the outgoing command in one transaction (saga table plus outbox); publishing after saving without an outbox recreates the dual-write problem.
2. Accept a reply only for the step currently `executing`; ignore duplicates and late replies for other steps (a duplicate reply must not advance the saga twice).
3. Each step has its own timeout; a scheduled check fails the step if it is still executing at the deadline, and the success reply cancels the check.
4. Every command and reply carries `saga_id`, `step_name` and a per-step idempotency key; logs record `saga_id, step, old_state -> new_state`.
5. Always publish an outcome event (`<SagaType>Completed` or `<SagaType>Failed`) so callers and read models are not left waiting.

Skeleton (Python, persistence and messaging behind interfaces):

```python
from dataclasses import dataclass, field

@dataclass
class Step:
    name: str
    action: str            # command type for the participant
    compensation: str
    timeout_s: int
    status: str = "pending"        # pending | executing | completed | failed | compensating | compensated
    result: dict | None = None

@dataclass
class Saga:
    saga_id: str
    saga_type: str
    data: dict
    steps: list[Step]
    state: str = "started"
    current: int = 0

class Orchestrator:
    def __init__(self, store, outbox, scheduler):
        self.store, self.outbox, self.scheduler = store, outbox, scheduler

    async def start(self, saga: Saga) -> None:
        async with self.store.transaction() as tx:
            await self._dispatch(tx, saga)

    async def on_step_completed(self, saga_id: str, step_name: str, result: dict) -> None:
        async with self.store.transaction() as tx:
            saga = await tx.load_for_update(saga_id)
            step = saga.steps[saga.current] if saga.current < len(saga.steps) else None
            if saga.state != "pending" or step is None or step.name != step_name or step.status != "executing":
                return                                   # duplicate or late reply: ignore
            step.status, step.result = "completed", result
            await self.scheduler.cancel(f"saga-timeout:{saga_id}:{step_name}")
            saga.current += 1
            if saga.current == len(saga.steps):
                saga.state = "completed"
                await self.outbox.add(tx, f"{saga.saga_type}Completed", {"saga_id": saga_id, **saga.data})
                await tx.save(saga)
            else:
                await self._dispatch(tx, saga)

    async def on_step_failed(self, saga_id: str, step_name: str, error: str, outcome_unknown=False) -> None:
        async with self.store.transaction() as tx:
            saga = await tx.load_for_update(saga_id)
            step = saga.steps[saga.current] if saga.current < len(saga.steps) else None
            if saga.state != "pending" or step is None or step.name != step_name:
                return
            step.status = "compensating" if outcome_unknown else "failed"   # timeouts: outcome unknown
            saga.state = "compensating"
            for s in reversed(saga.steps[: saga.current + 1]):
                if s.status in ("completed", "compensating"):
                    s.status = "compensating"
                    await self.outbox.add(tx, s.compensation, {"saga_id": saga_id, "step_name": s.name,
                                                               "original_result": s.result, **saga.data})
            await tx.save(saga)
            if not any(s.status == "compensating" for s in saga.steps):
                await self._finish_failed(tx, saga)

    async def on_compensated(self, saga_id: str, step_name: str) -> None:
        async with self.store.transaction() as tx:
            saga = await tx.load_for_update(saga_id)
            for s in saga.steps:
                if s.name == step_name and s.status == "compensating":
                    s.status = "compensated"
            await tx.save(saga)
            if saga.state == "compensating" and not any(s.status == "compensating" for s in saga.steps):
                await self._finish_failed(tx, saga)

    async def _dispatch(self, tx, saga: Saga) -> None:
        step = saga.steps[saga.current]
        step.status, saga.state = "executing", "pending"
        await self.outbox.add(tx, step.action, {"saga_id": saga.saga_id, "step_name": step.name,
                                                "idempotency_key": f"{saga.saga_id}:{step.name}", **saga.data})
        await self.scheduler.schedule(f"saga-timeout:{saga.saga_id}:{step.name}", after_s=step.timeout_s,
                                      payload={"saga_id": saga.saga_id, "step_name": step.name})
        await tx.save(saga)

    async def _finish_failed(self, tx, saga: Saga) -> None:
        saga.state = "failed"
        await self.outbox.add(tx, f"{saga.saga_type}Failed", {"saga_id": saga.saga_id, **saga.data})
        await tx.save(saga)
```

The timeout handler calls `on_step_failed(..., outcome_unknown=True)`; compensations are published in reverse order through the outbox. If participants must compensate strictly one at a time, dispatch the next compensation from `on_compensated` instead of publishing all at once.

## Participant handlers

```python
async def handle_reserve_items(cmd):
    existing = await reservations.find_by_key(cmd["idempotency_key"])
    if existing is None:
        try:
            existing = await reservations.reserve(cmd["order_id"], cmd["items"],
                                                  idempotency_key=cmd["idempotency_key"])
        except InsufficientStock as exc:
            return await reply("SagaStepFailed", cmd, error=str(exc))
    await reply("SagaStepCompleted", cmd, result={"reservation_id": existing.id})   # same reply on replays

async def handle_release_reservation(cmd):
    try:
        await reservations.release(cmd["order_id"])       # release by business key, works without original_result
    except ReservationNotFound:
        pass                                               # never reserved or already released: success
    await reply("SagaCompensationCompleted", cmd)          # always reply, even when nothing was undone
```

## Step timeouts

Different participants have different latency: payment authorization in seconds, label creation in minutes. Configure per step (`STEP_TIMEOUTS = {"reserve_inventory": 120, "process_payment": 60, "create_shipment": 900}`), never one global timeout that fires spurious compensations.

## Stuck sagas and monitoring

```sql
SELECT saga_type, state, count(*)
FROM sagas
WHERE state IN ('pending', 'compensating') AND updated_at < now() - interval '10 minutes'
GROUP BY saga_type, state;
```

Metrics: started, completed, failed and compensating counters per saga type; duration histogram by outcome; stuck count; compensation dead-letter size. Alert on any stuck compensation and on a drop in the completion ratio.

## Tests

- Inject a failure at each step index in turn; assert compensations ran for exactly the completed steps, in reverse order, and the outcome event is `Failed`.
- Deliver a step reply twice; assert the saga advanced once.
- Time out a step, then deliver its late success reply; assert compensation still runs and the final state is consistent.
- Make a compensation fail N times; assert retries, then dead-letter and alert.
- Restart the orchestrator mid-saga; assert it resumes from persisted state without re-executing completed steps.
