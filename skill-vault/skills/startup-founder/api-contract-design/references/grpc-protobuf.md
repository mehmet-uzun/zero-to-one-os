# gRPC and Protocol Buffers

The `.proto` files are the contract. Lint and breaking-change checks run with the repo's pinned Protobuf tooling (for example a buf or protolint version fixed in the repo); never with a globally installed binary of unknown version.

## Packages and versions

- Namespace by domain and major version: `package payments.v1;`. A breaking change creates `payments.v2` next to v1; never mutate an existing package incompatibly.
- One service per bounded capability; request and response messages per RPC (`GetTransactionRequest`, not a shared bag of fields), so each can evolve alone.

## Pick the RPC type from the traffic pattern

| Pattern | RPC type | Example |
|---|---|---|
| Request and single response | Unary | `GetTransaction` |
| Bulk read or export | Server streaming | `ListTransactions(...) returns (stream Transaction)` |
| Batch ingestion | Client streaming | `BatchRefund(stream RefundRequest)` |
| Live two-way channel | Bidirectional streaming | `WatchTransactionStatus` |

Choose by the real traffic, not by convenience: a unary call that returns 50k items should be server streaming or paginated (`page_size`, `page_token`, `next_page_token`).

```protobuf
syntax = "proto3";

package payments.v1;

import "google/protobuf/timestamp.proto";
import "google/rpc/status.proto";

service PaymentsService {
  rpc GetTransaction(GetTransactionRequest) returns (Transaction);
  rpc ListTransactions(ListTransactionsRequest) returns (stream Transaction);
  rpc BatchRefund(stream RefundRequest) returns (BatchRefundSummary);
}

message GetTransactionRequest {
  string id = 1;
}

message ListTransactionsRequest {
  string page_token = 1;
  int32 page_size = 2;
  TransactionStatus status_filter = 3;
}

message Transaction {
  string id = 1;
  int64 amount = 2;      // smallest currency unit
  string currency = 3;   // ISO 4217
  TransactionStatus status = 4;
  google.protobuf.Timestamp created_at = 5;
}

enum TransactionStatus {
  TRANSACTION_STATUS_UNSPECIFIED = 0;  // required zero value
  TRANSACTION_STATUS_PENDING = 1;
  TRANSACTION_STATUS_COMPLETED = 2;
  TRANSACTION_STATUS_FAILED = 3;
}

message RefundRequest {
  string transaction_id = 1;
  int64 amount = 2;
}

message BatchRefundSummary {
  int32 succeeded = 1;
  int32 failed = 2;
  repeated google.rpc.Status errors = 3;
}
```

## Error model

Return the standard status model (`google.rpc.Status`: `code`, `message`, `details[]`), never errors encoded inside response payloads. Map domain failures to standard codes:

| Situation | gRPC code | Closest HTTP |
|---|---|---|
| Invalid input | `INVALID_ARGUMENT` | 400 / 422 |
| Missing or bad credentials | `UNAUTHENTICATED` | 401 |
| Not allowed | `PERMISSION_DENIED` | 403 |
| Not found | `NOT_FOUND` | 404 |
| Duplicate | `ALREADY_EXISTS` | 409 |
| State does not allow the call | `FAILED_PRECONDITION` | 409 / 412 |
| Quota or rate limit | `RESOURCE_EXHAUSTED` | 429 |
| Deadline passed | `DEADLINE_EXCEEDED` | 504 |
| Transient, safe to retry | `UNAVAILABLE` | 503 |
| Bug or unexpected failure | `INTERNAL` | 500 |

Put structured detail (field violations, retry info) in `details[]`; keep `message` free of internals.

## Deadlines, cancellation, interceptors

- Every caller sets a deadline on every RPC; servers propagate the remaining deadline and cancellation to downstream calls so no orphaned work survives a cancelled request.
- Cross-cutting concerns (authentication, logging, tracing, retries, rate limiting) live in client and server interceptors, not duplicated per RPC.
- Retry only idempotent RPCs or those carrying an idempotency key, and only on transient codes.

## Field and schema evolution

- Never renumber or reuse a field number; numbers are the wire identity.
- Adding a field or enum value is compatible on the wire; consumers must tolerate unknown values (handle the `UNSPECIFIED` and unknown cases).
- Changing a field's type, number or `repeated`/`optional` cardinality is breaking. Renaming a field keeps the binary format but breaks JSON mapping and generated code.
- To deprecate while keeping the field, mark it `[deprecated = true]` and leave its number in place. Do not also list that number in `reserved`; `protoc` rejects a number that is both declared and reserved.
- After the field is fully removed, reserve both its number and its name so they cannot be reused:

  ```protobuf
  message Transaction {
    reserved 6;
    reserved "legacy_reference";
  }
  ```

- Enums: prefix values with the enum name and keep `_UNSPECIFIED = 0`.

## Transport and tooling

- Production service-to-service traffic uses mTLS; per-call authorization tokens (JWT or OAuth2 Client Credentials) travel in metadata.
- Enable server reflection only outside production, for tools such as grpcurl.
- Gate PRs with the pinned linter and a breaking-change check against the base branch; a breaking result requires a new package version or an approved migration.
