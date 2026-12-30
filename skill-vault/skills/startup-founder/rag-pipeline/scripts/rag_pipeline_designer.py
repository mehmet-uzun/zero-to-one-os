#!/usr/bin/env python3
"""RAG pipeline designer: requirements JSON -> component plan, sizing and diagram.

Standard library only. Produces a STARTING design to be validated with
chunking_optimizer.py and retrieval_evaluator.py, not a final answer.

It recommends categories (embedding tier, vector store kind, index type,
retrieval mode, rerank) with open-source example candidates, and sizes the
index (chunks, vectors, raw vector memory). It never embeds prices: costs are
computed only from a prices file you fill in from the provider's live pricing
page, and every figure is labelled "estimate - verify".

Usage:
  python3 rag_pipeline_designer.py requirements.json [-o design.json] [--prices prices.json]

requirements.json (required keys):
  document_types        list of: text | technical | code | scientific | legal | mixed
  document_count        int
  avg_document_size     int, characters
  queries_per_day       int
  query_patterns        list, e.g. ["factual", "keyword", "multi_hop", "conversational"]
  latency_requirement   real_time (<100 ms) | interactive (<500 ms) | batch
  accuracy_priority     0..1
  cost_priority         0..1
  maintenance_complexity low | medium | high   (how much ops work the team can carry)
optional keys:
  data_residency        "local_only" keeps every component self-hosted (no hosted API)
  existing_postgres     true when a relational database with a vector extension is already run
  multilingual          true when queries or documents span several languages
  multitenant           true when tenants must never see each other's documents

prices.json (optional, you fill it; nothing is assumed):
  {"as_of": "YYYY-MM-DD", "source": "<pricing page URL>",
   "embedding_usd_per_1m_tokens": 0.0, "rerank_usd_per_1k_queries": 0.0,
   "vector_store_usd_per_month": 0.0}
"""
import argparse
import json
import math
import sys
from pathlib import Path

CHARS_PER_TOKEN = 4
REQUIRED = ["document_types", "document_count", "avg_document_size", "queries_per_day", "query_patterns",
            "latency_requirement", "accuracy_priority", "cost_priority", "maintenance_complexity"]
EXAMPLES_AS_OF = "2026-10"


def scale(req):
    if req["document_count"] < 1_000_000 and req["queries_per_day"] < 1_000:
        return "small"
    if req["document_count"] < 100_000_000 and req["queries_per_day"] < 100_000:
        return "medium"
    return "large"


def chunking(req):
    types = set(req["document_types"])
    if "code" in types:
        return {"strategy": "code_aware", "max_tokens": 250, "overlap_tokens": 0,
                "why": "split on function/class boundaries (parser-based when available); keep the file path in metadata"}
    if types & {"technical", "scientific", "legal"}:
        return {"strategy": "heading_aware", "max_tokens": 400, "overlap_tokens": 50,
                "why": "structured documents: keep section headings with every chunk"}
    if "mixed" in types or len(types) > 2:
        return {"strategy": "per_type", "max_tokens": 400, "overlap_tokens": 50,
                "why": "mixed corpus: run chunking_optimizer.py per document type and pick per type"}
    if req["avg_document_size"] > 5000:
        return {"strategy": "paragraph", "max_tokens": 500, "overlap_tokens": 75,
                "why": "long prose: paragraph packing with 10-20% overlap"}
    return {"strategy": "sentence", "max_tokens": 300, "overlap_tokens": 1,
            "why": "short documents: sentence packing, one-sentence overlap"}


def embedding(req, sc):
    local = req.get("data_residency") == "local_only"
    types = set(req["document_types"])
    multi = bool(req.get("multilingual"))
    if "code" in types:
        tier = "code"
        examples = ["a code-specific embedding model (open or hosted)"]
        dims = "768-1024"
    elif (req["accuracy_priority"] > 0.7 and req["cost_priority"] <= 0.6) and not local:
        tier = "quality_api"
        examples = ["the hosted embedding API of your model provider (largest current tier)"]
        dims = "1024-3072 (often reducible: Matryoshka-trained models accept a smaller output dimension)"
    elif req["cost_priority"] > 0.6 or sc == "small" or req["latency_requirement"] == "real_time":
        tier = "fast_self_hosted"
        examples = ["multilingual-e5-small"] if multi else ["all-MiniLM-L6-v2", "bge-small-en"]
        dims = "384"
    else:
        tier = "balanced_open"
        examples = ["multilingual-e5-large"] if multi else ["bge-large-en", "e5-large", "all-mpnet-base-v2"]
        dims = "768-1024"
    return {"tier": tier, "example_candidates": examples, "dimensions": dims,
            "note": f"Examples as of {EXAMPLES_AS_OF}; verify availability, license and input limit before use. "
                    "Benchmark two candidates on your labelled queries; never mix models in one index.",
            "self_hosted": tier in ("fast_self_hosted", "balanced_open") or local}


def vector_store(req, sc, vectors):
    local = req.get("data_residency") == "local_only"
    if req.get("existing_postgres") and vectors < 10_000_000:
        kind, ex, why = "relational_db_extension", ["pgvector"], "reuses the database you already run; SQL filters and joins"
    elif sc == "small" and req["maintenance_complexity"] == "low":
        kind, ex, why = "embedded_library", ["FAISS (in-process)", "Chroma (embedded)"], "no extra service; fine for prototypes and small single-node workloads"
    elif local or req["maintenance_complexity"] in ("medium", "high"):
        kind, ex, why = "self_hosted_vector_server", ["Qdrant", "Weaviate", "Milvus"], "native payload filtering, quantization, replication under your control"
    else:
        kind, ex, why = "managed_vector_service", ["any managed vector database offering"], "least ops work; check data residency and lock-in"
    return {"kind": kind, "example_candidates": ex, "why": why,
            "must_have": ["native metadata filtering (filter during search, not after)",
                          "same distance metric as the embedding normalization (cosine on normalized vectors)"]
                         + (["tenant isolation: per-tenant collection or a mandatory tenant filter on every query"]
                            if req.get("multitenant") else [])}


def index(vectors, req):
    if vectors < 10_000:
        kind, tune = "flat (exact)", "no tuning; exact search is fast enough"
    elif vectors < 10_000_000:
        kind, tune = "HNSW", "M 16-32, ef_construction 100-200; tune ef_search on the recall@10 vs latency curve"
    else:
        kind, tune = "IVF+PQ (or HNSW with scalar quantization + rescoring)", "nlist ~ sqrt(N); tune nprobe; keep originals for rescoring the top candidates"
    if req["latency_requirement"] == "batch" and vectors < 1_000_000:
        kind, tune = "flat or IVF", "batch workload: favour exactness; IVF with nprobe tuning if flat is too slow"
    return {"type": kind, "tuning": tune}


def retrieval(req):
    patterns = set(req["query_patterns"])
    hybrid = (req["accuracy_priority"] > 0.7 or patterns & {"keyword", "exact", "identifier"}
              or set(req["document_types"]) & {"technical", "code", "legal"})
    mode = "hybrid" if hybrid else "dense"
    out = {"mode": mode, "candidates_k": 50 if hybrid else 20, "final_k": 5,
           "fusion": "reciprocal rank fusion (k=60) as the untuned default; weighted linear fusion only after tuning on labelled queries" if hybrid else None,
           "query_expansion": "multi-query or HyDE when recall is the bottleneck" if "conversational" in patterns else "only if recall is the bottleneck",
           "escalation": "graph or agentic retrieval only after hybrid + rerank has been measured and found insufficient"
                         if "multi_hop" in patterns else None}
    return out


def rerank(req):
    if req["latency_requirement"] == "real_time" or req["accuracy_priority"] < 0.6:
        return {"use": False, "why": "latency budget or accuracy priority does not justify a rerank step; revisit if precision@5 misses target"}
    return {"use": True, "model": "cross-encoder reranker (open-weight first; hosted optional)",
            "rerank_top_k": 20, "return_top_k": 5,
            "latency_budget": "measure on your hardware; a self-hosted cross-encoder over 20 short passages is usually tens of ms",
            "check": "the reranked top-1 must differ from the raw top-1 on some sample queries, otherwise it is a pass-through"}


def evaluation(req):
    return {"retrieval_metrics": ["precision@k", "recall@k", "mrr", "ndcg@k"], "k_values": [1, 3, 5, 10],
            "starting_targets": {"precision@5": 0.8, "recall@10": 0.85, "note": "set per use case with the owner"},
            "generation_metrics": ["faithfulness", "answer relevance", "context precision", "context recall"],
            "labelled_queries": "100+ real queries with judged relevant documents, stratified by query type",
            "regression_gate": "fail the build when any metric drops more than 0.05 below the frozen baseline"}


def sizing(req, chunk):
    chunk_chars = chunk["max_tokens"] * CHARS_PER_TOKEN
    chunks_per_doc = max(1, math.ceil(req["avg_document_size"] / max(chunk_chars, 1)))
    vectors = req["document_count"] * chunks_per_doc
    return {"chunks_per_document_est": chunks_per_doc, "vectors_est": vectors,
            "corpus_tokens_est": int(req["document_count"] * req["avg_document_size"] / CHARS_PER_TOKEN)}


def memory(vectors, dims_text):
    dims = max(int(x) for x in "".join(c if c.isdigit() else " " for c in dims_text.split("(")[0]).split())
    raw = vectors * dims * 4
    return {"dimensions_assumed": dims, "float32_gb": round(raw / 1e9, 2), "int8_scalar_quantized_gb": round(raw / 4 / 1e9, 2),
            "note": "raw vectors only; graph indexes and payloads add overhead"}


def costs(req, siz, rr, prices):
    if not prices:
        return {"status": "not computed", "how": "fill prices.json from the provider's live pricing page and pass --prices"}
    emb_rate = prices.get("embedding_usd_per_1m_tokens")
    initial = siz["corpus_tokens_est"] / 1e6 * emb_rate if emb_rate is not None else None
    query_tokens = req["queries_per_day"] * 30 * 20
    monthly_query_emb = query_tokens / 1e6 * emb_rate if emb_rate is not None else None
    rr_rate = prices.get("rerank_usd_per_1k_queries")
    monthly_rr = req["queries_per_day"] * 30 / 1000 * rr_rate if (rr["use"] and rr_rate is not None) else 0.0
    store = prices.get("vector_store_usd_per_month")
    monthly = None if None in (monthly_query_emb, store) else round(monthly_query_emb + monthly_rr + store, 2)
    return {"label": "estimate - verify", "as_of": prices.get("as_of"), "source": prices.get("source"),
            "initial_embedding_usd": None if initial is None else round(initial, 2),
            "monthly_usd": monthly,
            "assumptions": ["~4 characters per token", "~20 tokens per query", "30 days per month",
                            "re-embedding on model upgrade costs the initial figure again"]}


def diagram(plan):
    lines = ["```mermaid", "graph TB",
             "  A[Documents] --> B[Chunking: " + plan["chunking"]["strategy"] + "]",
             "  B --> C[Embedding: " + plan["embedding"]["tier"] + "]",
             "  C --> D[(Vector store: " + plan["vector_store"]["kind"] + ")]",
             "  Q[User query] --> R[Retrieval: " + plan["retrieval"]["mode"] + "]",
             "  D --> R"]
    if plan["retrieval"]["mode"] == "hybrid":
        lines += ["  B --> K[(Keyword index: BM25)]", "  K --> R"]
    if plan["rerank"]["use"]:
        lines += ["  R --> X[Rerank top 20 to top 5]", "  X --> G[LLM answer with citations]"]
    else:
        lines += ["  R --> G[LLM answer with citations]"]
    lines += ["  G --> E[Eval: recall@k, NDCG, faithfulness]", "```"]
    return "\n".join(lines)


def design(req, prices=None):
    missing = [k for k in REQUIRED if k not in req]
    if missing:
        raise ValueError(f"missing requirement keys: {missing}")
    sc = scale(req)
    ch = chunking(req)
    siz = sizing(req, ch)
    emb = embedding(req, sc)
    plan = {"scale": sc, "chunking": ch, "embedding": emb,
            "vector_store": vector_store(req, sc, siz["vectors_est"]),
            "index": index(siz["vectors_est"], req), "retrieval": retrieval(req), "rerank": rerank(req),
            "evaluation": evaluation(req), "sizing": siz, "memory": memory(siz["vectors_est"], emb["dimensions"])}
    plan["cost"] = costs(req, siz, plan["rerank"], prices)
    plan["architecture_diagram"] = diagram(plan)
    plan["next_steps"] = ["python3 chunking_optimizer.py <docs> -o chunking.json",
                          "build the index with the chosen components",
                          "python3 retrieval_evaluator.py --qrels qrels.json --run run.json -o eval.json",
                          "change one variable at a time until the targets hold"]
    return plan


def main(argv=None):
    p = argparse.ArgumentParser(description="Design a starting RAG pipeline from requirements.")
    p.add_argument("requirements")
    p.add_argument("--prices", help="prices JSON you filled from the provider's live pricing page")
    p.add_argument("-o", "--output")
    a = p.parse_args(argv)
    try:
        req = json.loads(Path(a.requirements).read_text())
        prices = json.loads(Path(a.prices).read_text()) if a.prices else None
        plan = design(req, prices)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if a.output:
        Path(a.output).write_text(json.dumps(plan, indent=2, ensure_ascii=False))
    print(f"Scale: {plan['scale']}  vectors ~{plan['sizing']['vectors_est']:,}  raw memory ~{plan['memory']['float32_gb']} GB float32")
    for key in ("chunking", "embedding", "vector_store", "index", "retrieval", "rerank"):
        print(f"- {key}: {json.dumps(plan[key], ensure_ascii=False)}")
    print(f"- cost: {json.dumps(plan['cost'], ensure_ascii=False)}")
    print(plan["architecture_diagram"])
    if a.output:
        print(f"Written: {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
