# Sequence diagrams

Interactions between participants over time: API calls, auth handshakes, request lifecycles, message flows between services.

## Participants

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Frontend
    participant API as API service
    participant DB as Orders DB
    U->>FE: Click "Pay"
```

- `actor` draws a person; `participant` draws a box.
- Declare participants explicitly, in reading order (user → frontend → backend → data), instead of letting first use decide the order.
- A name with spaces or punctuation needs an alias: `participant AS as Auth Service`. The short id is what messages use.
- Never use a Mermaid keyword as a participant id or alias: `note`, `end`, `loop`, `alt`, `opt`, `par`, `and`, `else`, `rect`, `critical`, `break`, `activate`, `deactivate`, `box`, `autonumber`, `class`, `state`, `click`, `link`. A notification service is `Notifier`, not `Note`.
- `box Aqua Backend ... end` groups participants under a shaded heading.

## Messages

| Syntax | Meaning |
|---|---|
| `A->>B: text` | Solid line with arrowhead: a call or request |
| `B-->>A: text` | Dotted line with arrowhead: a reply / return |
| `A->B: text` | Solid line, no arrowhead |
| `A-->B: text` | Dotted line, no arrowhead |
| `A-)B: text` | Solid line with open arrowhead: async, fire-and-forget |
| `A--)B: text` | Dotted line with open arrowhead: async reply |
| `A-xB: text` | Solid line ending in a cross: failed or rejected message |
| `A->>A: text` | Self-call |

Time flows downward; a message never goes "back in time".

## Activations

```mermaid
sequenceDiagram
    Client->>+Server: GET /orders/42
    Server->>+DB: SELECT order
    DB-->>-Server: row
    Server-->>-Client: 200 OK
```

`+` after the arrow activates the receiver, `-` before the arrow deactivates the sender. Every activation must be closed, or the parser complains about an inactive participant.

## Control blocks

| Block | Use |
|---|---|
| `alt condition` … `else other` … `end` | Mutually exclusive branches |
| `opt condition` … `end` | Optional step |
| `loop condition` … `end` | Repetition |
| `par label` … `and label` … `end` | Concurrent work |
| `critical label` … `option failure` … `end` | Must-complete section with failure handling |
| `break condition` … `end` | Early exit (stops the flow) |
| `rect rgb(240, 240, 255)` … `end` | Background highlight for a region |

Every block closes with its own `end`. Keep nesting to one level where possible; past two levels, split the scenario into two diagrams.

## Notes and numbering

```mermaid
sequenceDiagram
    autonumber
    participant GW as Gateway
    participant Auth as Auth service
    GW->>Auth: Validate token
    Note right of Auth: Checks signature and expiry
    Note over GW,Auth: mTLS between services
    Auth-->>GW: Claims
```

`autonumber` numbers every message, which helps when prose refers to steps.

## Example: login with error paths

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant FE as Frontend
    participant Auth as Auth API
    participant DB as User DB
    participant Cache as Session store

    U->>+FE: Submit credentials
    FE->>+Auth: POST /auth/login
    Auth->>+DB: Find user by email
    DB-->>-Auth: User record
    alt Unknown user or wrong password
        Auth->>DB: Increment failed attempts
        Auth-->>FE: 401 Invalid credentials
        FE-->>U: Show error
    else Valid credentials
        Auth->>Auth: Issue session token
        Auth->>+Cache: Store session
        Cache-->>-Auth: OK
        Auth-->>FE: 200 OK with token
        FE-->>U: Redirect to dashboard
    end
    deactivate Auth
    deactivate FE
```

## Example: async order processing

```mermaid
sequenceDiagram
    actor U as User
    participant GW as Gateway
    participant Orders as Order service
    participant Pay as Payment service
    participant Bus as Message queue
    participant Notifier as Notifier

    U->>GW: POST /orders
    GW->>Orders: Create order
    Orders->>Pay: Charge customer
    alt Payment confirmed
        Pay-->>Orders: Confirmed
        Orders-)Bus: Publish OrderConfirmed
        par Stock update
            Bus-)Orders: Reserve stock
        and Customer notice
            Bus-)Notifier: Send confirmation
        end
        Orders-->>GW: 201 Created
    else Payment declined
        Pay-->>Orders: Declined
        Orders-->>GW: 402 Payment required
    end
    GW-->>U: Result
```

## Checklist

- [ ] Participants declared in reading order, aliases for multi-word names, no keyword ids.
- [ ] Every request has its reply (or is explicitly async with an open arrowhead).
- [ ] Error and alternative paths shown with `alt` / `else`, not as unlabelled extra arrows.
- [ ] Activations balanced; blocks closed with `end`.
- [ ] One scenario per diagram; more than about 12 messages means split.
