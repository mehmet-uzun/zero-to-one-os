# State diagrams

Lifecycles and state machines: job states, order status, connection states, approval flows. Use `stateDiagram-v2`.

## Basics

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Confirmed : payment approved
    Pending --> Cancelled : payment failed
    Confirmed --> Shipped : carrier pickup
    Shipped --> Delivered : signed for
    Delivered --> [*]
    Cancelled --> [*]
```

- `[*]` is the start when it is the source of a transition and the end when it is the target.
- Transition label: `From --> To : event [guard] / action` in plain words. Keep it short; put detail in the caption.
- State ids are single tokens. For a readable name with spaces, declare an alias: `state "Payment processing" as Processing`.
- Never use `end`, `state`, `note` or other keywords as a state id.

## Composite states, choice and concurrency

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Review : submit
    state Review {
        [*] --> Checking
        Checking --> Approved : passes
        Checking --> ChangesRequested : fails
    }
    state decide <<choice>>
    Review --> decide
    decide --> Published : approved
    decide --> Draft : changes requested
    Published --> [*]
```

- `state Parent { ... }` nests a sub-machine with its own `[*]`.
- `state name <<choice>>` makes a branch point; `<<fork>>` and `<<join>>` split and merge concurrent paths.
- `--` on its own line inside a composite state separates concurrent regions.
- `direction LR` at the top changes layout direction.

## Notes

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Confirmed : payment approved
    Confirmed --> Completed : delivered
    note right of Confirmed
        Customer notified
        Stock reserved
    end note
    Completed --> [*]
```

A note describes what holds while in the state, not the transitions.

## Example: booking lifecycle with retries

```mermaid
stateDiagram-v2
    [*] --> Draft : create

    state "Pending payment" as Pending
    state "Payment processing" as Processing
    state "Payment failed" as PaymentFailed
    state "Cancellation requested" as CancelRequested
    state "Refund processing" as Refunding

    Draft --> Pending : submit
    Pending --> Processing : start payment
    Processing --> Confirmed : approved
    Processing --> PaymentFailed : declined
    PaymentFailed --> Pending : retry
    PaymentFailed --> Cancelled : retries exhausted

    Confirmed --> Active : check-in date reached
    Active --> Completed : check-out date reached
    Confirmed --> CancelRequested : customer cancels
    CancelRequested --> Refunding : approved
    Refunding --> Cancelled : refund complete

    Completed --> [*]
    Cancelled --> [*]

    note right of Confirmed
        Owner notified
        Calendar blocked
    end note
```

## Checklist

- [ ] Every state the code can reach appears; no state the code cannot reach.
- [ ] Every non-terminal state has an exit; terminal states lead to `[*]`.
- [ ] Failure, cancellation and retry paths are explicit and labelled.
- [ ] Transition labels name the event (and guard if it matters), not the implementation.
- [ ] At most about 9 states per diagram; push detail into composite states or a second diagram.
