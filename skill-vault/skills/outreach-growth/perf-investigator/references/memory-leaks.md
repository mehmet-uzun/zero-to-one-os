# Memory growth and leaks

A protocol for telling a real leak from warm-up growth, bounded caches and long-lived worker retention, and for proving a fix released the memory.

## Contents

- Leak protocol
- Forcing garbage collection and reading memory
- Heap snapshot comparison
- Classifying the growth
- Calibrating a leak harness
- Common leak sources

## Leak protocol

1. Reproduce the failing shape first: the same entry point, worker count, memory limit and input that showed the growth or OOM. Record the exact command.
2. Take a baseline after start-up and warm-up, not at process start.
3. Run the suspect workload repeatedly: N requests, N renders, N jobs or N loop iterations. Use at least 100 iterations before calling anything a leak.
4. Force garbage collection before each sample where the runtime allows it, so you measure retained memory, not garbage waiting to be collected.
5. Sample after each iteration (or every k iterations): heap used, RSS, native or external memory (buffers), open file descriptors, live connections in pools.
6. Compute growth per iteration with warm-up excluded: `python3 scripts/perfstats.py growth --warmup <k> --unit bytes samples.txt`. A plateau is warm-up or a bounded cache; steady linear growth is a leak candidate.
7. Take two heap snapshots of the same process (after warm-up and after N more iterations), diff them, and rank object families by retained size, not shallow size.
8. Follow the retainer path of the top growing families back to the owner (a global map, a listener list, a closure, a cache, a timer).
9. Fix at the owner, then rerun the same scenario and compare equivalent samples and snapshots.
10. Report: reproduce command, iterations, growth per iteration and R^2, dominant retained families, retainer path, classification and how firm it is, the fix and what was verified.

## Forcing garbage collection and reading memory

| Runtime | Force GC | Heap and process memory |
|---|---|---|
| Node.js | start with `node --expose-gc`, call `global.gc()` | `process.memoryUsage()` (heapUsed, rss, external, arrayBuffers); snapshots with `node --inspect` and DevTools, or `v8.writeHeapSnapshot()` |
| Python | `gc.collect()` | `tracemalloc` (`take_snapshot()`, `compare_to()`), RSS via `resource.getrusage` or `/proc/self/status` |
| JVM | `jcmd <pid> GC.run` | `jcmd <pid> GC.heap_info`, heap dump with `jcmd <pid> GC.heap_dump <file>` |
| Go | `runtime.GC()` | `runtime.ReadMemStats`, `pprof` heap profile (`go tool pprof -sample_index=inuse_space`) |
| Any process | n/a | RSS: `ps -o rss= -p <pid>`; file descriptors: `lsof -p <pid> | wc -l` or `ls /proc/<pid>/fd | wc -l` (Linux) |

RSS includes mapped files, shared libraries and allocator caches: RSS growth alone is triage evidence. When heap snapshots are available, prefer them; without snapshots or retainers, keep the classification "likely".

A sampling heap profile (allocation sampling) is not a heap snapshot: it shows where memory is allocated, not what retains it. Do not diff it as if it were a snapshot.

## Heap snapshot comparison

- Compare snapshots from the same process, taken at equivalent points (after GC, between iterations).
- Sort by retained-size delta. Read the top positive deltas first.
- For each top family, open the retainers or dominator tree: what holds the objects alive, and is that holder expected to grow?
- Repeat the scenario several times: memory that grows by the same amount each repetition is retained; memory that rises and falls is normal allocation.
- Report sizes in human units (KB, MB) together with object counts.

## Classifying the growth

| Dominant growth | Likely meaning | Next step |
|---|---|---|
| Rises then flattens after the first iterations | Warm-up: JIT, lazy initialization, pool fill, bounded cache reaching its limit | Not a leak; confirm the cap of any cache |
| Transformed source strings, module records, compiled code, bytecode, shape or property maps, in a long-lived shared worker (test runners, plugin hosts) | Module graph retained by a long-lived worker | Fix process lifetime or isolation of the worker, not application code |
| Application objects, caches without eviction, buffers, server or socket handles, timers, mock or fixture state, database handles | Lifecycle or cleanup leak | Find the owner via retainers and release it |
| Native or external memory, file descriptors, pool connections grow while the heap is flat | Native or handle leak outside the managed heap | Check close and release paths, pool checkout and return |
| Ambiguous names | Unknown | Inspect retainers or dominators before labelling; report "inconclusive" |

## Calibrating a leak harness

A harness that reports PASS on a fixed build proves nothing until it has shown it can FAIL:

1. Synthetic leak: add a deliberate module-level bucket that keeps every iteration's object. The harness must FAIL.
2. Pre-fix shape: run the harness against the code before the fix. It must FAIL.
3. Fixed shape: only now does a PASS mean the fix released the memory.

If the synthetic leak passes, the harness is broken, not the code fixed. Mirror the lexical scope of the real leak in the harness (the same closure shape, the same owner) instead of a generic loop. Write a new harness per leak rather than stretching an old one.

## Common leak sources

- Event listeners added on every mount, request or job and never removed.
- Timers and intervals that are never cleared when their owner ends.
- Closures that capture large objects and are stored in long-lived registries or emitters.
- Caches and maps keyed by request, user or ID with no size limit or TTL.
- Connections, streams, file handles or cursors not closed on error paths.
- Global or module-level arrays used as logs or queues.
- Test state that survives a file: missing teardown, module state not reset, unclosed database handles.

Example (browser or UI component, TypeScript):

```typescript
// Leaks: a new listener and a new interval on every mount, never removed
useEffect(() => {
  window.addEventListener('resize', onResize);
  setInterval(poll, 1000);
}, []);

// Released with the component
useEffect(() => {
  window.addEventListener('resize', onResize);
  const id = setInterval(poll, 1000);
  return () => {
    window.removeEventListener('resize', onResize);
    clearInterval(id);
  };
}, []);
```

Fix patterns: remove listeners and clear timers in the owner's teardown; bound caches (LRU with a size limit, TTL); use weak references for caches that may be collected under pressure; close resources in `finally` or the language's scoped-resource construct.
