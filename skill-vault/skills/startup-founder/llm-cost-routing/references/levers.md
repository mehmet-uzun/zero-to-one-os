# Cost levers: free wins first, tradeoffs last

Optimize **cost per completed task**, not cost per token. A pricier model that finishes in fewer turns can be cheaper; a cheap model that fails still bills its tokens, the retry and whatever the failure costs downstream. Read cost and quality together, per traffic class (an interactive path and a nightly job are different workloads even on one key).

Feature names, multipliers and availability differ by provider and change with releases. Check your provider's current documentation and pricing page; the figures below are the shape, not the numbers.

## 1. Order

| Kind | Levers | Why this position |
|---|---|---|
| Free wins | prompt caching, input-token hygiene, loop hygiene, output-token hygiene, batch processing | lower the bill without lowering quality; caching stays on permanently |
| Tradeoffs | budgets, reasoning depth or effort, model choice, multi-model architectures (cascade, gates, advisor, orchestrator) | each one changes what the model can do; overshooting costs quality |

Apply in this order even when a tradeoff promises a bigger saving: ranking by savings ceiling decides which levers are worth a diff, the order above decides the sequence. "No changes recommended" is a valid result on a small or already-lean bill.

## 2. Prompt caching (provider prompt-prefix cache)

- Every turn of an agent loop resends the whole growing conversation; caching reprices the repeated prefix at the cache-read rate. Largest single lever on long loops and shared system prompts.
- Prefix match: any byte change in the prefix invalidates everything after it. Stable content first (frozen system prompt, deterministic tool list in a fixed order), volatile content (timestamps, request ids, the question) after the last cache breakpoint.
- Common cache breakers: a timestamp or id interpolated into the system prompt, unsorted JSON or tool lists, a tool set that varies per request, switching models mid-conversation (caches are model-scoped), changing reasoning settings or output format mid-session, editing earlier turns.
- Verify from usage counters, never from code review: on a warm loop the cache-read token count should dominate uncached input and the cache-write count should be about one turn's worth. A cache-read count of zero across repeated identical-prefix requests means a silent invalidator.
- Cache probe: send one representative request twice, byte-identical, print the usage counters of both, fail if the second has no cache reads. It spends real tokens: run it with approval.
- TTL choice (where a provider offers several): a longer TTL writes at a higher premium (commonly about 2x input for one hour versus about 1.25x for a few minutes; verify). It pays only through the misses it prevents. Decide from the distribution of gaps between requests, not their average:
  ```bash
  python3 scripts/cost_model.py ttl --timestamps request_times.txt --ttl 300 3600 \
    --prices prices.json --tier small --prefix-tokens 3000
  ```
  Without timestamps, approximate with a Poisson rate: hit rate ~ 1 - e^(-rate x TTL).
- A hit rate below about 60% on a workload with a shared prefix is a caching target. A workload that is mostly unique per-request payload can never cache well; that is not a bug.
- Minimum cacheable prefix length differs by model; short prompts may silently not cache.

## 3. Response caching (your own cache of whole answers)

- Key by a hash of model, full prompt and every generation parameter (sorted JSON).
- Cache only deterministic outputs (temperature 0 or the provider's deterministic setting). Never cache sampled, personalized or time-sensitive answers.
- Semantic caching (serve a stored answer for a query whose embedding is very close, for example cosine > 0.95) raises hit rates on repeated questions but can serve a wrong answer for a subtly different question. Use it only where answers do not depend on details that embeddings blur (numbers, names, negation), and evaluate it.
- Search or research pipelines: key results by a hash of the normalized query and mode (fast or thorough) so paid calls are never repeated.

## 4. Input hygiene

- Large reference document in every prompt: move it behind a retrieval tool, unless most calls need most of it (then cache it).
- Prose in the system prompt that restates tool schemas: delete it.
- Many or heavy tool schemas (past roughly 10K tokens): load rarely used tools on demand where the platform supports deferred loading.
- Images and PDFs: downscale to what the task needs; vision cost scales with pixel area, not information.
- Large tables: let code compute over a mounted file instead of pasting the table.
- Broad data-dump tools: narrow accessors and `limit`, `fields`, `date_range` parameters.
- Unbounded user input: count tokens at ingestion, then truncate, summarize or reroute oversize payloads.
- Prompts written for older models make newer ones over-work: audit and trim them, then re-measure.
- Caveat: a smaller prefix is not automatically a cheaper task; the model may spend turns fetching what it used to read inline. Validate on the eval.

## 5. Loop hygiene (only for deep loops with bulky accumulating results)

- Clearing old tool results is a context-window tool, not a savings lever: each clear rewrites the cached conversation. Clear rarely and in large batches.
- Server-side compaction pays only in sessions long enough to need it.
- **Retention policy per observation type, with a frozen prefix.** Keep per type: dedupe adjacent identical values (keep the latest) and keep the last N (for example one screenshot and the last 20 thoughts). Pruning must never rewrite the part of the context that is already written to the provider cache: freeze the visibility mask of the cached prefix and apply dedupe and limits only to the unfrozen tail (a frozen item stays visible if an equal item exists in the tail). Otherwise every prune invalidates the cache and costs more than it saves. Cache breakpoints are scarce (providers allow a handful): one on the system prompt, the rest rotating over the newest observations. Reported token savings of about 40% from this design are the author's claim; measure from cache-read counters on your own traffic.
- Subagents for self-contained bulky steps: the nested loop absorbs its tool results and returns one line, optionally on a cheaper model. Skip when the deciding model needs the intermediate context; the subagent starts a fresh, uncached prefix.

## 6. Output hygiene

- The output cap (`max_tokens` or equivalent) is a backstop, not a tuning knob. Hitting it truncates the answer; treat a truncation stop as a failed attempt. Set caps per endpoint from the measured p95 output length, generous for agentic work.
- Shorten visible output by specifying the exact shape with an example, or a schema (JSON with defined fields beats free text).
- Stop sequences as early exits: a sentinel such as `<CANNOT_ANSWER>` the model emits instead of explaining at length.

## 7. Batch processing

Many providers price asynchronous batch requests at a large discount (often about half; verify), stacking with caching. Use it for anything no one waits on: evaluations, backfills, scheduled jobs. Results arrive within a window, not instantly; batch requests are single-shot, so a tool loop must be flattened (pre-fetch inputs) to batch.

## 8. Tradeoffs, one notch at a time against the eval

1. **Reasoning depth or effort** (where the model exposes it): sweep levels on the same model before touching the model. Research and knowledge work often shows flat curves (lower depth nearly as accurate for much less); long-horizon coding shows a real tradeoff. Test each level in its own session; byte-identical requests except the setting.
2. **Re-run failures at higher depth**: when a checker exists (tests, validator), run everything cheap and re-run only the failures at a higher setting.
3. **Task budgets** (token ceilings the model sees and paces itself against): set from the loop's p90 usage, then tighten while watching pass rate.
4. **Model choice, last**: check for a newer model in the same tier before stepping down; price candidates on your own traffic as cost per completed task, including the larger model at lower depth; price the hardest tenth of tasks, where the bill is decided. Step down one tier at a time, resetting depth to that tier's default and re-sweeping.
5. **Before building a cascade**, measure the simpler alternative: the most capable model at lower depth. One model keeps one cache namespace; a cascade forfeits cache reuse across its models.
6. **Two-model shapes** (validate like architecture changes): an advisor (cheap executor consults a strong model on hard steps) pays only when the consult is gated by a cheap, reliable signal; an orchestrator (strong planner, cheap workers) pays only when there is bulk, parallel work to hand off.

## 9. Measurement discipline

- Every run that calls a paid model spends money: present the plan with the expected number of runs and cost, get it approved once as a budget.
- One lever per diff, applied and measured against the previous kept configuration; a lever that saves money and loses accuracy is reverted.
- Never keep or revert on a one-case swing; repeat trials. Validate caching on a warm cache (measure from the second request).
- Plot configurations as quality versus cost per task and choose from the Pareto frontier.
- After cutover, confirm the savings in real usage data, attributable to this workload (separate keys or workspaces per project make that possible).

## 10. Workload shape to lever

| Where the cost is | Reach for | Skip when |
|---|---|---|
| Same system prompt and tools re-billed on every call | prompt caching; longer TTL or keep-alive when gaps exceed the short TTL | something dynamic sits above the breakpoint (move it), or calls are hours apart |
| Large reference document in every prompt | retrieval tool | each call needs most of the document |
| Many or heavy tool schemas | deferred tool loading | under ~10K schema tokens |
| Images, PDFs, big tables | downscale; compute over files | nothing to extract or compute |
| Bulky results piling up in a long loop | server-side compaction or clearing, subagents | loops are short |
| Long visible responses | output shape with an example; cap as backstop; stop sentinel | |
| Bounded decisions (classify, route, filter, triage) on a big model | gates: rule -> classic classifier -> small model, fail-closed (see gate-patterns.md) | no stable label set, or wrong answers are cheap to fix |
| Structured text extraction on a big model | regex-first, model only for low-confidence items | free-form, highly variable text |
| Reasoning dominates and the eval has headroom | lower depth first, then a model tier down | always a capability trade |
| No one waits on the response | batch | a user is waiting |
