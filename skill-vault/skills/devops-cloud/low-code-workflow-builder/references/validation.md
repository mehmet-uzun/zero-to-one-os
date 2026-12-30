# Validation

Validation is iterative: configure, validate, read the messages, fix, repeat. Two to three rounds is normal.

## Severity

| Level | Meaning | Action |
|---|---|---|
| error | blocks execution or activation: `missing_required`, `invalid_value`, `type_mismatch`, `invalid_reference`, `invalid_expression` | must fix |
| warning | `best_practice`, `deprecated`, `performance` | fix unless you consciously accept it |
| suggestion | `optimization`, `alternative` | optional |

## Profiles (when your tooling offers them)

| Profile | Use |
|---|---|
| minimal | quick check while editing: required fields only |
| runtime | recommended before deployment: required fields, types, allowed values, basic dependencies |
| ai-friendly | fewer false positives for generated configs |
| strict | production review: best practices, performance, security; noisy during development |

## Error types and fixes

- `missing_required`: look up the required fields for this operation, add the field.
- `invalid_value`: the message lists allowed values; use one (`operation: "post"`, not `"send"`).
- `type_mismatch`: convert (`limit: 100`, not `"100"`).
- `invalid_expression`: add `{{ }}` and the `=` prefix, check quotes and the field path (see expressions).
- `invalid_reference`: node name typo or deleted node; fix the name, or remove stale connections.

Example result shape: `{valid, errors:[{type, property, message, fix}], warnings:[...], suggestions:[...], summary:{errorCount, warningCount}}`. Check `valid` before assuming success; fix errors first, one at a time.

## Whole-workflow checks

Node configurations, connections (no references to missing nodes), expressions (syntax and references), flow (no cycles that should not exist, no disconnected nodes, one trigger per flow unless intended). `scripts/lint-workflow.py` covers the structural and common-mistake checks offline.

Common structural findings:
- connection to a non-existent target: remove the stale entry or add the node;
- circular dependency: restructure, use Split in Batches for loops;
- multiple triggers: remove extras or split into separate workflows;
- disconnected node: connect or remove.

## Auto-sanitization

Many editors and APIs repair operator structure on save: binary operators lose the single-value flag, unary operators gain it, IF and Switch get complete condition metadata. They cannot repair broken connections, branch-count mismatches (three Switch rules but two outputs wired), or corrupt states the API rejects. Do not hand-edit what the tool repairs.

## Acceptable false positives

Judge each against the use case:

| Warning | Acceptable when | Fix when |
|---|---|---|
| no error handling | simple, obviously-failing, test, non-critical notification | production data |
| no retry | the API retries itself, operation idempotent, manual trigger | flaky external services, unattended runs |
| no rate limiting | internal API, low volume, server-side limits | public APIs, high volume |
| unbounded query | small known dataset, aggregation, development | large production tables |

Write down accepted warnings in the handover.

## Recovery strategies

1. **Start fresh** when the config is badly broken: minimal valid node, add features one at a time, validate after each.
2. **Binary search** when it validates but behaves wrongly: disable half the nodes, test, repeat, on a copy.
3. **Clean stale connections** for "node not found" after renames or deletions.
4. **Auto-fix with preview** for operator-structure problems: preview, review, apply.

## Do and do not

Do: validate after every significant change; read whole messages; use the runtime-level check before deployment; keep a list of accepted warnings.
Do not: fix all errors at once; use strict mode while exploring; deploy with unresolved errors; ignore all warnings; claim a workflow works because validation passed (validation is not execution).

## Reporting

"Validated" means structure and configuration passed. "Verified" means a real run exercised the path and the output was read. Say which one you have, and name each path you did not run. Static validation after an edit does not prove the edited path works.
