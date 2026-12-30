# In-app test hook (debug builds only)

When you own the app, a small test hook makes E2E tests faster and less flaky than scraping the UI: tests read typed state directly and step time deterministically. This file is a pattern, not a tool; implement it in the app's own language.

## 1. Two hooks worth having

| Hook | Contract | Why |
|---|---|---|
| State read | Returns a concise JSON document of the decision-relevant, currently visible state: mode or screen, key values, visible entities, flags, timers. No history. | Assertions on typed values instead of label text; works for self-drawn UI that UIA or the terminal cannot read |
| Time advance | `advance(ms)` steps the app's update loop in fixed increments (for example 1/60 s per step) and renders once at the end, or a fake clock injected at startup | Animations, debounces, timeouts and game loops become deterministic; no sleeps |

Keep the state document small and stable (field names are a test contract). Include a note of the coordinate system if positions are exposed. The same contract for canvas or WebGL apps in the browser (a page function returning the state JSON plus `advanceTime(ms)`) is covered by the e2e-test-authoring skill's canvas reference.

## 2. Safety rules for a hook that listens

If the hook is exposed over a socket (desktop or mobile app driven from a test process):

1. **Debug configuration only.** Compile the hook only in debug builds and make release builds fail to link it (a build-configuration condition on the dependency, plus a CI job that builds release and checks the hook symbols are absent).
2. **Loopback only.** Bind `127.0.0.1` and `::1`, never `0.0.0.0`. Remote access, if ever needed, is the job of a separate authenticated proxy on the host, never of the app.
3. **One-use boot token.** The app prints a boot token once to its local log at start. The test harness immediately exchanges it for an in-memory-only session token; the boot token stops working seconds later, so anything that scrapes the log afterwards holds a dead credential.
4. **Capability tiers.** Tokens carry the smallest tier the run needs:
   - `observe`: screenshot, element tree, state reads, health check.
   - `interact`: observe plus tap or click, swipe or scroll, type.
   - `mutate`: interact plus writes to state keys.
   - `restore`: mutate plus restoring a saved state snapshot.
   Default to `interact`; higher tiers only by an explicit owner action. Tokens are short-lived (for example one hour).
5. **Audit.** Every authenticated mutating request writes one audit line (time, identity, endpoint, key), with secrets redacted.
6. **Exclusive control.** Acquire a lock before an action sequence and release it after, so two agents or a human and an agent do not interleave input.
7. **Typed, explicit state.** Only fields explicitly marked as snapshot-eligible are readable or writable; types are JSON-native (string, bool, numbers, arrays, string-keyed maps, optionals); keys are unique. Generation of accessors fails loudly instead of emitting a lossy hook.
8. **Restore safely.** A snapshot from an older build is rejected (schema check) and discarded, never half-applied; cap the request body size.

## 3. Using it in tests

- Arrange with state writes only when the test is not about that path; drive the behavior under test through the visible UI. A demo or acceptance run drives every step through the UI, never through state writes.
- Assert both: the visible UI (what the user sees) and the state document (what the app believes).
- Report evidence tiers separately: state set by a fixture, the real provider UI shown, and real external-provider success are three different claims.

## 4. When the hook cannot be added

Do not modify the app or replace an installed production build just to add a hook. Prefer the platform's existing UI test harness; when a separate QA build is needed, give it its own app identifier and non-production entitlements so it can sit next to the production install.
