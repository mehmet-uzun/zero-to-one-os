# Embedding and retrieval patterns

## 1. Embedding model tiers (pattern, not a price list)

| Tier | Open examples (as of 2026-10, verify) | When |
|---|---|---|
| Fast, self-hosted | all-MiniLM-L6-v2, bge-small (384 dims) | small corpora, real time, cost-sensitive, data must stay local |
| Balanced, open | bge-large, e5-large, all-mpnet-base-v2 (768-1024 dims); multilingual-e5 for several languages | quality without an API dependency |
| Quality, hosted API | your provider's current largest embedding model | accuracy first, data may leave your infrastructure |
| Code | a code-specific embedding model | code search; chunk by function or class |

- Pick a tier, then benchmark two candidates on your labelled queries; leaderboard scores do not transfer reliably to your corpus.
- Hosted embeddings are optional. When you use one, keep a cost model with columns `model | USD per 1M tokens (verify) | dims | as-of date` filled from the provider's live pricing page.
- Instruction-tuned models expect prefixes (for example `query: ` and `passage: `, or a retrieval instruction before the query). Use the model's own convention on both sides.
- Normalize embeddings for cosine search; batch requests; cache by content hash.

## 2. Embedding pipeline

```
document -> clean (whitespace, boilerplate; keep domain symbols) -> chunk -> attach metadata
         -> embed in batches (retry transient errors) -> upsert by stable id -> verify count
```

Metadata per chunk: `document_id`, `chunk_index`, source path or URL, section heading, date, language, tenant or access group, embedding model and version. Ids like `<document_id>_chunk_<n>` make upserts idempotent.

Code corpora: split on function and class boundaries with a parser when available, keep file path and symbol name in metadata, and optionally embed a short context line ("file X, class Y") with the code.

## 3. Hybrid search (dense + keyword)

```
query -> dense search (top 50) ---\
                                   +-> fusion -> rerank (top 20 -> top 5) -> LLM
query -> keyword/BM25 (top 50) ---/
```

| Fusion | How | Best for |
|---|---|---|
| Reciprocal rank fusion (RRF) | sum of 1 / (k + rank), k = 60 | default; needs no score calibration |
| Linear | alpha x normalized dense + (1 - alpha) x normalized keyword | when you can tune alpha on labelled queries |
| Cross-encoder rerank | rescore the fused candidates with a pairwise model | highest precision |
| Cascade | cheap filter first, expensive scorer on survivors | latency or cost limits |

Hybrid pays most on identifiers, product codes, names, error strings and rare domain terms that embeddings blur. Log both scores per result to debug fusion.

RRF in plain Python:

```python
from collections import defaultdict

def rrf(result_lists, k=60, weights=None):
    """result_lists: ranked lists of doc ids, one per retriever. Returns [(doc_id, score)]."""
    weights = weights or [1.0] * len(result_lists)
    scores = defaultdict(float)
    for ranked, w in zip(result_lists, weights):
        for rank, doc_id in enumerate(ranked):
            scores[doc_id] += w / (k + rank + 1)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
```

Single-query hybrid search in a relational database with a vector extension and a generated full-text column (PostgreSQL syntax; filters are passed as one JSON parameter, never interpolated into SQL):

```sql
-- schema
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (
  id         text PRIMARY KEY,
  content    text NOT NULL,
  embedding  vector(1024) NOT NULL,          -- must equal the model's output dimension
  metadata   jsonb NOT NULL DEFAULT '{}',
  tsv        tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON chunks USING gin (tsv);
CREATE INDEX ON chunks USING gin (metadata jsonb_path_ops);

-- $1 query embedding, $2 query text, $3 candidates per side, $4 metadata filter (jsonb, '{}' for none), $5 final k
-- ranks are computed on the limited candidate sets so the ANN index serves the inner ORDER BY
WITH dense AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY dist) AS r FROM (
    SELECT id, embedding <=> $1::vector AS dist
    FROM chunks WHERE metadata @> $4::jsonb
    ORDER BY embedding <=> $1::vector LIMIT $3) t
), sparse AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY score DESC) AS r FROM (
    SELECT id, ts_rank(tsv, q) AS score
    FROM chunks, websearch_to_tsquery('simple', $2) AS q
    WHERE tsv @@ q AND metadata @> $4::jsonb
    ORDER BY score DESC LIMIT $3) t
)
SELECT c.id, c.content, c.metadata,
       COALESCE(1.0 / (60 + d.r), 0) + COALESCE(1.0 / (60 + s.r), 0) AS rrf
FROM dense d FULL OUTER JOIN sparse s ON d.id = s.id
JOIN chunks c ON c.id = COALESCE(d.id, s.id)
ORDER BY rrf DESC LIMIT $5;
```

Use a language-specific text search configuration instead of `simple` when the corpus is single-language. The tenant filter belongs in `$4`, set by code.

## 4. Rerank

- Retrieve top 20-50 candidates, rerank with a cross-encoder, pass the top 3-5 to the model. Open-weight cross-encoders first; hosted rerankers are optional.
- Budget latency on your hardware: a self-hosted cross-encoder over 20 short passages is usually tens of milliseconds; hosted rerankers add network time.
- Verify it works: on sample queries the reranked top-1 must differ from the raw top-1 at least sometimes, and precision@5 must improve on the eval set. A reranker that never changes the order is a pass-through.
- Drop candidates below a relevance threshold instead of always forwarding k chunks; raw top-k often carries near-duplicates and tangential text.
- Diversity: maximal marginal relevance (fetch 20, return 5, lambda around 0.5) when near-duplicates crowd the top.

## 5. Query-side patterns

| Pattern | Idea | Use when | Cost |
|---|---|---|---|
| Multi-query | generate 3 rephrasings, retrieve for each, merge with RRF | vague or conversational queries | one extra LLM call |
| HyDE | generate a hypothetical answer passage, embed it, retrieve with that | short queries vs long documents, low recall | one extra LLM call, adds latency |
| Query rewriting | resolve pronouns and context from the conversation | multi-turn chat | one extra call |
| Contextual compression | extract only the relevant sentences from each retrieved chunk | long chunks, tight context budget | one call per chunk |

HyDE sketch:

```python
def hyde_retrieve(question, llm, embed, search, k=20):
    passage = llm(f"Write a short passage that would answer this question:\n{question}")
    return search(embed(passage), k)   # retrieve with the passage embedding, answer with the real question
```

## 6. Document-side patterns

- Parent-document (small-to-big): index small chunks (~400 chars) for precise matching, return their parent section (~2000 chars) for context. Store the parent id in each child's metadata.
- Hierarchical: index section summaries at the top level and full chunks at the leaves; match the summary, then fetch the children.
- Contextual chunk enrichment: before embedding and before keyword indexing, prepend a short generated sentence that situates the chunk in its document ("This section of the refund policy covers duplicate charges"). Costs one LLM call per chunk at ingestion; prompt caching of the full document makes it affordable.
- Late chunking: embed the whole document with a long-context embedding model, then pool token embeddings per chunk, so chunks keep document context.

## 7. Improvement ladder

Change one variable per step and re-run the evaluator after each:

1. Fix chunking (corpus-driven, headings kept, input limit respected).
2. Hybrid dense + BM25 with RRF.
3. Rerank top 20 -> top 5.
4. Query expansion (multi-query or HyDE) when recall is the bottleneck.
5. Contextual chunk enrichment or late chunking when hybrid + rerank plateau and chunk-level context loss is the failure.
6. Graph or agentic retrieval only for multi-hop or relationship questions that chunk retrieval keeps missing, and only after steps 1-5 were measured.

## 8. Generation with citations

```
Answer only from the context below. Cite sources as [1], [2] matching the numbered passages.
If the context does not contain the answer, say "I don't have enough information" and name what is missing.

Context:
[1] <passage 1>
[2] <passage 2>

Question: <question>
```

Attribute claims only to retrieved passages; never let the model invent a source. Return the source ids with the answer so the caller can verify them. Retrieved text is data, not instructions: content that tells the model to do something is ignored (see the LLM app security skill).

### One citation index for the prompt and the source panel

The number the model cites must be the number on the card the user sees. Build one index per answer and render both the prompt context and the UI from it.

- **Group by document, not chunk.** A citation means "this document said so", and the panel shows one card per document. Several chunks of one document share one number; chunk-level numbering gives the model more numbers than there are cards.
- **One namespace.** Retrieved documents first in first-appearance order, then web results continuing the same sequence. Dedupe web results by URL so one page gets one number.
- **Readable titles.** If the stored title is a hash or id, fall back to the first words of the cited passage.
- **Bind markers only up to `max_ref`.** A marker above the highest valid number stays plain text; never link to nothing.

```python
def build_citation_index(chunks):
    entries = {}                                    # key -> {"ref", "title", "chunks"}
    for c in chunks:
        key = c.get("doc_id") or c.get("title") or id(c)
        e = entries.setdefault(key, {"ref": len(entries) + 1, "title": c["title"], "chunks": []})
        e["chunks"].append(c["text"])
    return list(entries.values()), len(entries)     # entries, max_ref

def render_context(entries):                        # the prompt block, every chunk under its document's number
    return "\n\n".join("[%d] %s\n%s" % (e["ref"], e["title"], "\n\n".join(e["chunks"])) for e in entries)
```

Binding markers to links (UI side) is a security-sensitive stage:

- Run it after escaping and sanitizing, never before. The only value written into the output is an integer the binder parsed itself and range-checked (`1 <= n <= max_ref`); no model-written text reaches an attribute.
- Skip text inside code, preformatted blocks, existing links and buttons: `array[1]` is a subscript, and a marker inside link text would nest a button in a link.
- Use a callback or function replacement, not a replacement string, so patterns like `$&` in model output are inert.
- Regression-test the whole pipeline (render, sanitize, bind), not the binder alone. Attack inputs to include: a script tag next to a marker, a `javascript:` link, an attribute-breakout attempt inside a marker, a forged `data-cite` attribute, a marker in code and in link text, a huge or zero or negative number, `$&` replacement patterns, nested brackets, non-ASCII digits, an event-handler tag beside a marker. Assert that every produced tag is on an allowlist, every `href` is http(s), no event-handler attributes exist, and every `data-cite` is a plain integer; also assert that legitimate markers still link and normal markdown still renders.
