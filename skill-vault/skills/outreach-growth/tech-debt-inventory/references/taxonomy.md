# Debt taxonomy and thresholds

Five classes. Every inventory item gets one class, a severity, and a handling method.

| Class | What it is | Signals (default thresholds) | Handle with |
|---|---|---|---|
| Code | Hard-to-change code | cyclomatic > 10 warn, > 20 critical; function > 50 lines; > 5 parameters; nesting > 4; duplicated blocks (6+ lines, 3+ copies); empty catch; magic numbers; commented-out code | safe-refactor, dead-code-cleaner |
| Architecture | Structure that limits change | circular dependencies; file > 500 lines; class > 20 methods; layer violations; god object; tight coupling (high fan-in and fan-out) | `module-interface-design`, then safe-refactor |
| Test | Missing or untrustworthy tests | coverage < 80% on critical paths; no integration tests for key flows; flaky tests; unit suite > 10 min; tests asserting nothing | write characterization tests first |
| Documentation | Docs that mislead or are absent | no README or setup steps; undocumented public API; no decision records; docs that contradict the code; TODO without ticket | doc update, delete stale docs |
| Infrastructure | Delivery and operation gaps | manual deploy; no CI; no monitoring or alerting; outdated runtime; environments that differ; no rollback | ops work, separate backlog |

The scanner covers the Code class and part of Architecture automatically. Test, documentation and infrastructure debt come from inspection: coverage reports, CI configuration, dependency audit (`npm audit`, `pip-audit`, `cargo audit`, `go list -m -u all`) and a short manual read of the top hotspots. Mark each such item with its evidence.

## Complexity metrics

- Cyclomatic is the primary metric: 1-5 low, 6-10 moderate, 11-20 high, 21+ very high. Warn at 10, critical at 20.
- Cognitive complexity is secondary (nesting-weighted); use it to break ties between functions with equal cyclomatic score.
- A switch or match with one return per case is not complex: do not count it as critical.
- Long and complex together is the priority signal; long and trivial (a table of constants) is not debt.
- Exclude generated code, migrations, vendored code, lockfiles. Tests are excluded by default.

## Severity

| Severity | Examples |
|---|---|
| critical | complexity > 20 and function > 50 lines; known exploitable dependency; production bug traced to the item |
| high | complexity > 20; function > 100 lines; hotspot with fix commits and no tests |
| medium | complexity 11-20; large file; empty catch; duplicate block; marker without trigger |
| low | TODO comment; too many parameters; marker with trigger |

## Deliberate and inadvertent debt (Fowler quadrant)

Use only to decide the handling, not the rank: reckless and deliberate gets fixed first; prudent and deliberate is scheduled; inadvertent debt is a learning item (process or review change), and prudent inadvertent debt is fixed opportunistically.

## Status lifecycle

identified, analyzed, prioritized, planned, in progress, done (verified by rescan), won't fix (record the reason).
