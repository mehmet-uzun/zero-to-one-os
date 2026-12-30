# Vector store, index and lifecycle

Selection criteria last longer than product names. Names below are open-source examples; verify each is maintained and fits your license before choosing.

## 1. Vector store kind

| Kind | Examples | Choose when | Watch out |
|---|---|---|---|
| Embedded library (in-process) | FAISS, Chroma embedded | prototypes, offline or batch jobs, single node, pure vector search | metadata filtering is weak or absent; you own persistence and concurrency |
| Relational DB extension | pgvector | you already run the database, < ~10M vectors, need SQL filters, joins and transactions | tune the ANN index and memory yourself |
| Self-hosted vector server | Qdrant, Weaviate, Milvus | rich filtering, quantization, replication, data must stay on your infrastructure | ops work: backups, upgrades, sharding |
| Managed vector service | any managed offering | least ops, elastic scale | data residency, lock-in, per-vector pricing |
| Search engine with dense vectors | engines that combine BM25 and kNN | hybrid keyword + vector at any scale in one system | heavier to run than a pure vector store |

By corpus size and update rate (a starting point, not a rule): under ~1M documents with weekly updates, a database extension avoids new infrastructure; up to ~10M with daily updates, a self-hosted vector server; above that with real-time updates, a replicated server or managed service.

## 2. Index type by vector count

| Index | Vectors | Build | Search | Memory | Recall |
|---|---|---|---|---|---|
| Flat (exact) | < 10K | instant | slowest | full | 100% |
| IVF | 10K - 1M | needs training | fast | full | 95-99% |
| HNSW | quality default up to ~10M | slow | fastest | full + graph | ~99% |
| PQ / IVF+PQ | > 10M or memory-bound | needs training | fast | 16-32x smaller | 90-95% |

Tuning knobs:

- HNSW: `M` (links per node, 16-32), `ef_construction` (100-200 at build), `ef_search` at query time. Raise `ef_search` until recall@10 stops improving, then pick the point that meets the latency target.
- IVF: `nlist` around sqrt(N); `nprobe` trades speed for recall. Sweep it on your queries.
- Save trained indexes (IVF, PQ); training is the expensive part. Rebuild, do not retrain in place.
- Benchmark recall@10 against an exact (flat) search on a sample, at the expected concurrency. Never trust default parameters.

## 3. Memory optimization

- Raw size = vectors x dimensions x 4 bytes (float32). 10M x 1024 dims is ~41 GB before index overhead.
- Scalar quantization (int8): ~4x smaller with small recall loss. Keep the originals (on disk) and rescore the top candidates with full precision (quantize, search, rescore).
- Product quantization: 16-32x smaller; larger recall loss; for very large collections.
- Smaller embeddings: Matryoshka-trained models accept a reduced output dimension (for example 1024 -> 512) with a small quality drop. Measure on your queries.
- Keep large payloads on disk; keep only what filters need in memory.

## 4. Filtering and multi-tenancy

- Use the store's native filter so the filter runs during the vector search. Post-filtering top-k throws away results and silently lowers recall, worst for selective filters.
- Index the payload fields used in filters (keyword, integer, date). Unindexed filters are the usual cause of slow filtered search.
- Define and validate the metadata schema before ingestion; inconsistent types break filters at query time.
- Multi-tenant: a collection per tenant, or a mandatory tenant filter added by code (never by the prompt) on every query. Test that a query for tenant A never returns tenant B documents.
- Access permissions belong in the filter too: retrieve only what the asking user may read.

## 5. Dense and sparse together

Stores that support named vectors can hold a dense vector and a sparse (BM25 or learned sparse) vector per point and fuse at query time. Otherwise keep a separate keyword index and fuse in the application (see retrieval-patterns.md).

## 6. Consistency rules (silent-failure sources)

1. Index dimension equals the embedding model's output dimension.
2. Distance metric matches the normalization: cosine or dot product on unit-normalized vectors, consistently at index and query time.
3. One embedding model and version per index. Mixed versions produce meaningless similarities. Store the model name and version with every vector.
4. The same model embeds documents and queries (with the model's own query and passage prefixes when it uses them).
5. Chunks fit the model's input limit; longer text is truncated without an error.
6. Results carry their score and metadata so later stages can filter, rank and explain.

## 7. Ingestion and lifecycle

- Key the embedding cache by a hash of the chunk content plus model version; unchanged chunks are never re-embedded.
- Upsert by a stable id derived from the source document and chunk position, so re-ingestion updates instead of duplicating. Verify: ingest the same file twice, the vector count must not change.
- Batch embedding calls within rate limits; retry only transient errors with exponential backoff.
- Deletes: soft-delete (tombstone flag filtered at query time), then compact periodically.
- Embedding model upgrade: full re-embed into a new index, evaluate it against the old one with the same qrels, then switch traffic (blue-green). Keep the old index until the new one passes.
- Save the embedding configuration (model, version, dimension, normalization, chunking config, preprocessing) next to the index so it can be regenerated.

## 8. Quality checks after embedding

- Known-similar pairs: pick 10-20 pairs that should be near each other and 10-20 that should not; check the similarity ordering.
- Run the labelled queries through `retrieval_evaluator.py` and compare against the BM25 baseline.
- Report: items embedded, dimension, storage size, embedding time, and the cost estimate from the prices you were given.

## 9. Operations

Monitor query latency percentiles, recall on a fixed probe set, index size, and embedding drift. Plan backups and a rebuild procedure before you need them.
