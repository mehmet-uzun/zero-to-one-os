# Orders, payments and idempotency

## Contents

- Tables
- Create flow with a persisted key
- State machine
- Rules

## Tables

```sql
CREATE TABLE orders (
  id               uuid PRIMARY KEY,
  customer_id      uuid NOT NULL,
  amount_minor     bigint NOT NULL CHECK (amount_minor > 0),
  currency         char(3) NOT NULL,
  status           text NOT NULL DEFAULT 'pending',   -- see state machine
  idempotency_key  text NOT NULL UNIQUE,              -- created with the row, never regenerated
  provider_ref     text UNIQUE,                       -- opaque provider object id (store up to 255 chars)
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE payment_events (                          -- dedupe, see external-api-integration
  provider    text NOT NULL,
  event_id    text NOT NULL,
  event_type  text NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (provider, event_id)
);

CREATE TABLE refunds (
  id              uuid PRIMARY KEY,
  order_id        uuid NOT NULL REFERENCES orders(id),
  amount_minor    bigint NOT NULL CHECK (amount_minor > 0),
  idempotency_key text NOT NULL UNIQUE,
  provider_ref    text UNIQUE,
  status          text NOT NULL DEFAULT 'pending'
);
```

Never store card numbers, security codes or full payment-method details; keep the provider's token or payment-method ID and display metadata (brand, last four) only if the provider returns it.

## Create flow with a persisted key

1. Compute the amount and currency on the server from your catalog and the customer's cart.
2. In one transaction insert the `orders` row with a fresh `idempotency_key` (UUID) and status `pending`.
3. Call the provider's create endpoint with that key (and with your order ID in the provider's metadata field for later lookup).
4. Store `provider_ref` and return the client secret or hosted-page URL to the client.
5. On timeout, a 5xx or a process restart, retry the same call with the same stored key. A second row for the same cart is a bug.
6. The same key with different parameters raises an idempotency error by design. Fix the caller; never catch and ignore it.

Idempotency keys have provider-defined lifetimes; a retry after the window creates a second object, so a reconciliation job must look for orphans (`pending` orders with no `provider_ref`, provider objects with no order).

## State machine

```
pending -> requires_action -> processing -> paid -> (partially_refunded | refunded)
   |             |                |           \-> disputed -> (paid | lost)
   \-> failed    \-> failed       \-> failed
pending -> canceled
```

- Transitions come from verified webhook events (or from re-reading the provider object), one transition function, guarded by the current state; an event that would move backwards is ignored and logged.
- `paid` triggers fulfillment exactly once: make the fulfillment step itself idempotent (unique constraint on `order_id` in the fulfillment table).
- Refund requests insert a `refunds` row with its own idempotency key first, then call the provider; the sum of non-failed refunds must never exceed the captured amount (enforce in the database or under a row lock).
