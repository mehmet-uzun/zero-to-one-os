# Deepening

How to deepen a cluster of shallow modules safely, given its dependencies. Uses the vocabulary in [../SKILL.md](../SKILL.md): module, interface, seam, adapter.

## Dependency categories

Classify each dependency of the candidate. The category decides how the deepened module is tested across its seam.

| Category | Examples | Treatment |
|---|---|---|
| In-process | Pure computation, in-memory state, no I/O | Always deepenable: merge the modules, test through the new interface. No adapter. |
| Local-substitutable | Dependencies with a local stand-in (embedded database, in-memory filesystem) | Deepenable if the stand-in exists. Test with the stand-in in the suite. The seam is internal; no port at the external interface. |
| Remote but owned | Your own services across a network (internal APIs, queues) | Define a port at the seam. The deep module owns the logic; transport is an injected adapter. Production uses an HTTP/gRPC/queue adapter, tests an in-memory one. |
| True external | Third-party services you do not control | Inject the dependency as a port; tests supply a mock adapter. |

Recommendation shape for remote-but-owned: "Define a port at the seam, implement a network adapter for production and an in-memory adapter for testing, so the logic sits in one deep module even though it is deployed across a network."

## Seam discipline

- One adapter is a hypothetical seam, two is a real one. Introduce a port only when at least two adapters are justified.
- Internal seams (private, used by the module's own tests) stay out of the external interface.

## Testing: replace, do not layer

- Unit tests on the old shallow modules become waste once tests at the deepened interface exist; delete them.
- Write new tests at the deepened interface and assert on observable outcomes, not internal state.
- Tests should survive internal refactors. If a test must change when the implementation changes, it is testing past the interface.
