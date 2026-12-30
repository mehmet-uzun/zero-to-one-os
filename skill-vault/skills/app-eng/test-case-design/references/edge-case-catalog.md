# Edge-case catalog

Use this as a checklist while deriving cases from the requirement. Write cases from the requirement, not from what the code does; a case copied from the code finds no bug.

## Mandatory edge cases (every feature)

1. Null or undefined input
2. Empty string, array, object
3. Invalid type passed
4. Boundary values (min and max)
5. Error paths (network failure, database error, permission denied, timeout)
6. Race conditions (concurrent operations)
7. Large data (10,000+ items, long strings)
8. Special characters (unicode, emoji, whitespace, quotes, SQL metacharacters)

## Boundary matrix

For each constrained input (length, range, count, page size):

| Case | Expected |
|---|---|
| min - 1 | rejected (400 or 422, validation message) |
| min | accepted |
| a typical middle value | accepted |
| max | accepted |
| max + 1 | rejected |
| zero items, one item, maximum items | handled |
| first page, last page, out-of-range page | handled |

Also: exactly at a limit vs one past it, 10,000-character paste into a text field, RTL text where applicable.

## State edges

- Invalid state transitions
- Concurrent modification of the same record
- Refresh or retry in the middle of a mutation
- Operation still in flight when the view is torn down

## Challenge categories (try to break it)

Happy-path tests only confirm the code works when everything is perfect. Add cases from each:

- Unexpected input: `null`, `undefined`, `""`, `[]`, `{}`, `0`, `-1`, `NaN`, `Infinity`; a required prop or field missing.
- Malformed data: API returns `{ data: null }` instead of `{ data: [] }`, a response with missing fields, extra unexpected fields, dates in the wrong format, numbers as strings.
- Error states: 500, 401 mid-action (expired session), 403, 404, timeout.
- What must NOT happen: deleting one record does not delete other users' records; a read-only user cannot trigger a write; XSS payloads in input are sanitized; sensitive fields (password, secret) never appear in responses.
- Rapid or concurrent actions: double-click on submit, repeated rapid requests, unmount while async work is in flight.

When a case fails, first ask whether the code is wrong. Do not edit the expectation to match the current output without understanding why.

## Case card fields

| Field | Content |
|---|---|
| id | `TC-<area>-<n>`, linked to the acceptance criterion number |
| category | unit, integration, e2e, manual, contract, property |
| setup | preconditions, fixtures, data (use factories, never hardcoded ids) |
| steps | numbered actions, each with its expected result |
| expected | the specific assertion, specific message or field, not only a status code |
| priority | P0 (business-critical, security), P1 (major, common flows), P2 (minor, edge) |
| pattern | `file:line` of an existing test to follow |

Group the plan into critical (basic functionality), important (edge cases, error handling) and nice-to-have (performance, security, corner cases).

## Property-based candidates

Use properties instead of examples when the input space is large and the rule is universal: serialize then deserialize returns the original, sorting preserves length and order, encode then decode round-trips, idempotent operations, parsers accept every valid input. Keep example tests alongside; let the framework shrink failures to a minimal case.
