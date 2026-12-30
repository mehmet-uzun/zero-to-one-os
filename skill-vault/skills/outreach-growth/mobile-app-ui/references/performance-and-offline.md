# Mobile performance and offline behavior

## Budgets and measurable targets

Frame budget: 16.7 ms at 60 Hz, 8.3 ms at 120 Hz. Anything longer drops frames.

| Metric | Default target | How to measure |
|---|---|---|
| Frame rate during scroll and animation | 60 fps minimum, 120 on high-refresh devices | Framework performance overlay, platform profiler |
| Cold start to first useful screen | under about 1.5 to 2 s on a mid-range device | Release build, stopwatch or startup trace |
| Memory baseline | stable over a long session; no growth after navigating back and forth | Platform memory profiler (Instruments, Android Studio, DevTools) |
| Battery | no measurable drain while idle; background work batched | Platform energy tools over a long session |
| Touch response | visual feedback within one frame | Profiler, slow-motion video |

These are starting targets; agree real numbers per app and track them before and after changes.

**Measure on the worst realistic device**: a low-end Android phone and an older iPhone, release or profile builds (debug builds are slower; simulators are faster than devices), realistic data volumes (1000+ list items), throttled network.

## Lists (all frameworks)

| Framework | Use | Never |
|---|---|---|
| React Native | FlashList or LegendList (or FlatList) with stable `keyExtractor`, memoized item, `getItemType` for mixed rows | `ScrollView` + `.map()` |
| Flutter | `ListView.builder` / `GridView.builder` / slivers, `const` item widgets | `ListView(children: list.map(...))` for dynamic data |
| SwiftUI | `List` or `LazyVStack` in a `ScrollView`, stable ids | `ForEach` over `indices` of a mutable array |
| Compose | `LazyColumn` with `key = { it.id }` and `contentType` for mixed rows | `Column` + `verticalScroll` + loop for long data |

Also: move expensive work out of item render (format once, precompute), size images to their display size and cache them, separate item types for heterogeneous lists so recycling pools match.

## Animation

- Animate only transform (translate, scale, rotate) and opacity. Animating width, height, position, margin, padding, corner radius or shadows recalculates layout or repaints every frame.
- Run animations off the JS/UI-logic thread: React Native Reanimated or the native driver; SwiftUI and Compose animation APIs; Flutter implicit and explicit animations with `const` children.
- Timing: micro-interactions 100 to 200 ms ease-out, standard transitions 200 to 300 ms, page transitions 300 to 400 ms; springs for interruptible motion. Respect reduced motion. Motion design detail lives in `ui-motion`.

## Memory and cleanup

- Every subscription, listener, timer, controller and stream has a matching cleanup (effect cleanup, `dispose()`, `onDisappear`/`.task` cancellation, `DisposableEffect`).
- Guard state updates after async work (`mounted` checks in Flutter, ignore stale results after unmount in React Native, structured concurrency in Swift and Kotlin).
- Downsample large images; avoid holding full-resolution bitmaps in lists.
- Strip debug logging from release builds.

## Battery and background work

- Batch network requests; avoid polling (use push or server events); pause work when the app is backgrounded.
- Use the platform schedulers (WorkManager, BGTaskScheduler) with constraints (charging, unmetered) for heavy sync.
- Location: lowest accuracy and frequency that the feature needs; stop updates when not visible.

## Offline and sync

Decide the strategy per data type:

```
Read-only (catalog, articles)     -> cache with TTL; ETag / Last-Modified revalidation
User-owned (notes, todos)         -> local database + sync queue; last-write-wins or field merge
Collaborative (shared documents)  -> CRDT or OT; do not hand-roll
Critical (payments, inventory)    -> server is the source of truth; optimistic UI only with server confirmation
```

| Conflict strategy | When |
|---|---|
| Last-write-wins (timestamps) | simple data, single user |
| Server wins | critical transactions |
| Client wins | offline-first single-user apps |
| Field-level merge | rich records edited on several devices |
| Vector clocks / CRDT | real-time collaboration |

Sync queue checklist:
- [ ] Every change is written locally first, then queued as `{action, payload, timestamp, attempt}`.
- [ ] Queue drains FIFO when the network returns; retries use exponential backoff with jitter and a retry cap.
- [ ] Requests are idempotent (client-generated ids or idempotency keys) so retries cannot duplicate.
- [ ] Delta sync: fetch changes since the last sync cursor instead of full reloads; paginate with cursors, not offsets.
- [ ] The server returns the merged state and the client replaces its local copy with it.
- [ ] UI shows offline state, pending changes and sync failures; nothing is silently dropped.
- [ ] Cache invalidation policy defined (TTL, LRU size cap); compressed payloads.

## Tokens and secrets

- Access tokens short-lived and in memory; refresh tokens in secure storage (Keychain, Keystore-backed storage, `expo-secure-store`, `flutter_secure_storage`), rotated on use.
- On 401: refresh once, retry the original request once, otherwise log out; guard against retry loops.
- No secret API keys in the app bundle (it can be unpacked); privileged calls go through your backend. Never log tokens or personal data.
- Certificate pinning only with a planned rotation path; a wrong pin bricks the app's networking.
