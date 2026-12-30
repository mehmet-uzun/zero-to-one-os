# Ranking pipelines (candidate pipeline pattern)

For any "pick the top K items for a (user, context)" problem: content feeds, search reranking, retrieval-augmented reranking, task prioritizers, notification triage, ad selection. This is the plumbing around a scoring function, not model design or training. The six-stage shape is common in public recommender writeups (for example the open-sourced feed algorithm published by a large social network under Apache 2.0); this note is an independent description.

## Six stages

| # | Stage | Job | Concurrency |
|---|---|---|---|
| 1 | Source | Fetch candidates from one or more origins | Sources run in parallel |
| 2 | Hydrator | Add the metadata that filters and scorers need | Independent hydrators in parallel |
| 3 | Filter | Drop candidates that must never be shown (blocked, expired, duplicate, ineligible) | Sequential; each filter sees fewer items |
| 4 | Scorer | Assign one or more scores | Sequential chain; later scorers see earlier scores |
| 5 | Selector | Sort by final score, take top K (or a stratified mix) | Single operation |
| 6 | SideEffect | Cache served ids, log impressions, emit events, update counters | Asynchronous; never blocks the response |

Why this order: know what exists before paying to enrich it; many filters need hydrated data; scoring is the expensive stage so filter first; a scorer chain composes learned scoring, diversity reranking and business rules; selection after scoring keeps scoring deterministic and cacheable; side effects last and asynchronous.

## Workflow

1. Clarify, in one round: what items, what input context, which language and runtime.
2. Candidate sources: in-network (owned, followed, subscribed) plus out-of-network (retrieval, trending, similar to liked). One source is valid too.
3. Hydrations: for each filter and scorer, what data does it need that the source lacks?
4. Filters: duplicate, self, age, block or mute, previously served, eligibility. Cheap before expensive, universal before user-specific.
5. Scorer chain: primary scorer (learned or heuristic), then combiner (multi-action with weights), then diversity, then business rules.
6. Selector: descending by final score, top K, or a stratified mix.
7. Side effects: all fire-and-forget (unawaited promise, goroutine, background task).
8. Generate a runnable scaffold in the user's stack with tests. No pseudocode presented as code.

## Trade-offs to surface, never default silently

1. Single score vs multi-action. A single model predicts relevance; changing behavior means retraining. Multi-action predicts the probability of several actions (read, like, share, skip, report) and combines them with positive and negative weights at serving time; changing behavior means changing weights, no retraining. Recommend multi-action when tuning will be frequent.
2. Isolated vs joint scoring. Isolated scoring scores each candidate independently: deterministic, cacheable, composes with reranking. Joint scoring lets candidates see each other: more expressive, non-deterministic across batches. Default to isolated.
3. Online vs offline. Online runs per request (budget about 100 to 300 ms). Offline batch pre-computes and caches: lower latency, lower freshness. Hybrid: retrieval offline, ranking online.

## Scorer cookbook (short)

Weighted sum of action probabilities; MMR or a diversity penalty for repeated authors or topics; position debiasing; business-rule boosts and caps applied last and logged so they can be audited.

## Filter cookbook (short)

Deduplicate by canonical id; drop self-authored and blocked; age cutoff; previously served window; eligibility and policy flags; cap per source to protect diversity.

## Anti-patterns

- Scoring before filtering (compute wasted on items that will be dropped).
- Synchronous side effects blocking the response.
- A single relevance score when the product must tune several objectives (engagement, safety, diversity, ads).
- Joint scoring as the default.
- Inventing benchmark numbers; the honest answer is "depends on workload, measure it".
- Naming your artifact after someone else's product brand; use neutral names such as "candidate pipeline" or "ranking pipeline".
