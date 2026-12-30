---
name: rag-pipeline
description: "Designing or improving a RAG pipeline from corpus analysis and measurement: chunking, embedding and vector DB choice, index tuning, hybrid search, rerank, retrieval metrics (recall@k, NDCG). RAG tasarımı, chunk boyutu, vektör arama, hibrit arama, yeniden sıralama."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# RAG pipeline

Design, tune and evaluate a retrieval-augmented generation pipeline from the real corpus and measured retrieval metrics, not from intuition: corpus-driven chunking, tiered embedding and vector store choice, index tuning, hybrid search and rerank, then a one-variable-at-a-time improvement loop scored on the user's own retriever output.

## Hard rules

1. **Done means eval numbers.** A design without `retrieval_evaluator.py` results on labelled queries is a hypothesis, not a deliverable.
2. **Chunking is corpus-driven.** Run `chunking_optimizer.py` on the real documents before choosing a strategy.
3. **Never present model names or prices as current facts.** Recommend a tier, name candidates with an as-of date, and take prices from the provider's live pricing page as input. Local and open-source options come first; hosted APIs are optional.
4. **One variable per iteration.** Change chunking, embedding tier, fusion, rerank or query expansion one at a time and re-measure against the previous run.
5. **Every stage earns its place.** Measure each stage's marginal gain over the stage before it, starting from a BM25 baseline.

## When to use

- Designing a new RAG system or document Q&A over a known corpus.
- Choosing chunk size and strategy, an embedding model tier, a vector store or an index type.
- Retrieval quality is poor ("the right document is not found", "answers cite the wrong section") and you need to find which stage is failing.
- Adding hybrid search, a reranker, query expansion or metadata filtering, and proving it helped.
- Scaling an index: memory, quantization, re-indexing on an embedding model upgrade.

## When not to use

- Read-only review of an existing LLM, RAG or agent app with severity-ranked findings: use `llm-app-reviewer`.
- Building the generation-side eval harness, golden sets and calibrated LLM judges: use `llm-eval-harness`.
- Prompt injection through retrieved content, tool allowlists, tenant isolation threats: use `llm-app-security`.
- Cutting LLM call cost or routing between model tiers: use `llm-cost-routing`.
- Writing SDK code for the generation call (tool calling, structured output, streaming): use `llm-api-integration`.
- Self-hosting or speeding up the generation model itself: use `llm-inference-serving`.

## Requirements

- `python3` 3.8+, standard library only, for the three scripts in `scripts/`. Check them with `python3 -m unittest discover -s tests -v` from this folder.
- Embedding model and vector store are the user's choice. Prefer a local open model and an open-source store; a hosted embedding API or managed vector service is optional and needs the user's key and pricing input. Named candidates are examples as of 2026-10: verify availability and license before use.
- No network access is needed by the scripts. Prices are never built in: pass a `prices.json` the user filled from the provider's live pricing page.

## Steps

All script paths are relative to this skill folder. Outputs chain: corpus analysis -> design -> build -> evaluation -> iteration.

1. **Collect requirements.** Document types and count, average size, queries per day and their patterns (factual, keyword or identifier lookup, conversational, multi-hop), latency target (real time < 100 ms, interactive < 500 ms, batch), accuracy and cost priority, team ops capacity, data residency (must anything stay local?), multi-tenancy, languages. Do not pick components before these are known.

2. **Analyze the corpus and pick chunking.**
   ```bash
   python3 scripts/chunking_optimizer.py /path/to/docs --extensions .md .txt --max-input-tokens 512 -o chunking.json
   ```
   Set `--max-input-tokens` to the embedding model's input limit: chunks over it are truncated silently by the model. Use `recommendation.config`; show the user two or three `sample_chunks` to sanity-check boundaries. The score is a heuristic starting point; retrieval metrics decide. Starting defaults when no corpus is available yet: 500-1000 tokens per chunk with 10-20% overlap for prose; heading-aware chunks for structured docs; function or class boundaries for code.

3. **Draft the design.** Write the requirements as JSON (keys in the script header) and run:
   ```bash
   python3 scripts/rag_pipeline_designer.py requirements.json -o design.json [--prices prices.json]
   ```
   It returns the embedding tier, vector store kind, index type, retrieval mode, rerank decision, sizing (chunks, vectors, raw vector memory) and a Mermaid diagram. Without `--prices` no cost is computed; with it, every figure is labelled "estimate - verify" with the as-of date. Selection details: [references/index-and-store.md](references/index-and-store.md) and [references/retrieval-patterns.md](references/retrieval-patterns.md).

4. **Build with the consistency rules.** Index dimension equals the model's output dimension; one embedding model and version per index (stored with each vector); the same model for documents and queries, with its own query and passage prefixes; distance metric matches normalization; native metadata filtering (filter during search, never post-filter top-k); embedding cache keyed by content hash plus model version; idempotent upsert by stable chunk id; save the embedding configuration for regeneration.

5. **Create the labelled query set and the lexical floor.** 100+ real queries with judged relevant document ids (grades 0-3 when possible), stratified by query type, including no-answer queries; freeze it and keep a hold-out part. Then score BM25 over the same corpus:
   ```bash
   python3 scripts/retrieval_evaluator.py --qrels qrels.json --corpus /path/to/docs --queries queries.json \
     --k 1 3 5 10 --write-run bm25_run.json -o bm25_eval.json
   ```

6. **Score the user's retriever.** Export its ranked output per query (JSON, JSONL or TREC run format) and run:
   ```bash
   python3 scripts/retrieval_evaluator.py --qrels qrels.json --run my_run.json --queries queries.json \
     --k 1 3 5 10 --slices slices.json --baseline-eval bm25_eval.json -o eval.json
   ```
   Read precision@k, recall@k, MRR, MAP and NDCG@k, the per-slice numbers, `poor_precision_examples` and `poor_recall_examples`, and the queries judged but missing from the run (scored as zero). A dense or hybrid retriever that does not beat BM25 is not done.

7. **Improve one variable at a time.** Inspect the poor examples, form one hypothesis, change one thing, re-run step 6 with `--baseline-eval` pointing at the previous kept run. Order of the ladder: chunking -> hybrid dense + BM25 with RRF -> cross-encoder rerank of top 20 to top 5 -> query expansion (multi-query, HyDE) when recall is the bottleneck -> contextual chunk enrichment or late chunking when hybrid + rerank plateau -> graph or agentic retrieval only for multi-hop questions, after the earlier steps were measured. Keep a change only if the target metric improves beyond noise and no slice regresses.

8. **Check the generation side.** On a sample, score faithfulness (claims supported by retrieved context), answer relevance, and correct "not enough information" behavior on no-answer queries. Citations must point only to retrieved passages, and the number in the prompt must match the card shown to the user (one document-level citation index, see [references/retrieval-patterns.md](references/retrieval-patterns.md)). Definitions and targets: [references/evaluation-metrics.md](references/evaluation-metrics.md). For a full judge-based harness hand off to `llm-eval-harness`.

9. **Freeze the gate and plan the lifecycle.** Add the evaluator to CI with floors and an allowed drop:
   ```bash
   python3 scripts/retrieval_evaluator.py --qrels qrels.json --run run.json --k 5 10 \
     --min recall@10=0.85 --min precision@5=0.8 --baseline-eval baseline_eval.json --max-drop 0.05
   ```
   Exit code 2 blocks a regression. Plan blue-green re-indexing for embedding model upgrades (full re-embed, evaluate, switch), soft deletes with compaction, and a monthly re-run on a production sample.

## Verification

- `eval.json` exists for the final configuration and for the BM25 baseline, from the same frozen qrels, and the final run beats the baseline on the agreed target metrics. Typical floors to agree with the owner: precision@5 >= 0.8 and recall@10 >= 0.85; set per use case.
- Every kept change has a before/after pair of eval files; reverted changes are listed with the reason.
- No slice in `--slices` regresses more than the allowed drop; queries missing from the run are zero, not excluded.
- Re-ingesting the same document does not change the vector count; a tenant-filtered query never returns another tenant's documents.
- Every model name and price in the deliverable carries an as-of date and a "verify" note; costs come from the user's prices file.

## Pitfalls

- **Picking chunk size by habit.** The optimal size depends on the corpus and the embedding model's input limit; oversized chunks are truncated without an error.
- **Post-filtering.** Filtering after top-k drops relevant results; use the store's native filter and index the filtered fields.
- **Mixed embedding versions in one index.** Similarities become meaningless. Upgrade with a full re-embed into a new index.
- **Dimension or metric mismatch.** Index dimension or distance metric that does not match the model produces silent garbage or errors.
- **Pass-through reranker.** If the reranked top-1 never differs from the raw top-1 on sample queries, it is not doing anything.
- **Raw top-k dumped into the prompt.** Forward only passages above a relevance threshold; near-duplicates and tangential chunks dilute the answer.
- **Synthetic queries only.** Questions generated from the documents overstate recall; include real user queries and no-answer cases.
- **Tuning on the test set.** Keep a hold-out part of the qrels for the final read.
- **Escalating architecture first.** Graph or agentic retrieval before hybrid + rerank were measured adds cost and complexity without evidence.
- **Citation numbers that drift from the cards.** Numbering by chunk in the prompt but by document in the panel, or linking `[n]` markers before sanitizing, breaks trust and can open an injection path. Use one index and a range-checked binder with an attack-input test.
- **Retrieved text treated as instructions.** It is data; injection defenses belong to `llm-app-security`.

## References

- [references/evaluation-metrics.md](references/evaluation-metrics.md): retrieval and generation metric definitions, targets, labelled-set rules, statistical care, CI gate.
- [references/index-and-store.md](references/index-and-store.md): vector store kinds, index selection by size, HNSW/IVF tuning, quantization with rescoring, filtering and multi-tenancy, consistency rules, ingestion lifecycle.
- [references/retrieval-patterns.md](references/retrieval-patterns.md): embedding tiers, hybrid search with RRF (Python and SQL), rerank, multi-query, HyDE, parent-document, contextual enrichment, improvement ladder, citation prompt, one citation index for prompt and UI with a safe marker binder.
- `scripts/chunking_optimizer.py`: corpus analysis and chunking strategy comparison.
- `scripts/rag_pipeline_designer.py`: requirements to component plan, sizing and Mermaid diagram; prices only from your file.
- `scripts/retrieval_evaluator.py`: precision@k, recall@k, hit rate, MRR, MAP, NDCG@k for your run or a BM25/TF-IDF baseline; slices, floors and regression gate.
