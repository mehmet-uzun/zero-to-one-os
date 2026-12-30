#!/usr/bin/env python3
"""Retrieval evaluator: IR metrics for YOUR retriever's ranked output.

Standard library only. Scores a run (ranked document ids per query) against
relevance judgments (qrels):

  precision@k, recall@k, hit_rate@k, MRR, MAP, NDCG@k (graded when the qrels carry grades)

Two ways to get a run:
  --run FILE                 your retriever's output (the normal case)
  --corpus DIR --queries F   a built-in lexical baseline (BM25 by default, TF-IDF optional)
                             over a folder of .txt/.md files; doc id = file stem.
                             Use it as the floor every dense/hybrid setup must beat.

Run formats (auto-detected):
  JSON   {"q1": ["d3", "d1", ...]}  or  {"q1": [{"doc_id": "d3", "score": 0.91}, ...]}
  JSONL  {"query_id": "q1", "doc_ids": ["d3", "d1"]}  one query per line
  TREC   q1 Q0 d3 1 0.91 tag      (whitespace separated, rank order by rank column)

Qrels formats:
  JSON   {"q1": ["d1", "d2"]}  binary,  or  {"q1": {"d1": 2, "d2": 1}}  graded (0 = not relevant)
  TREC   q1 0 d1 2

Queries (needed for the baseline and for query-length analysis):
  [{"id": "q1", "text": "..."}]  or  {"queries": [...]}  ("query" is accepted for "text")

Gates (exit code 2 when any gate fails, so CI can block a regression):
  --min recall@10=0.85 --min precision@5=0.8     absolute floors on aggregate metrics
  --baseline-eval prev.json --max-drop 0.05      flag any metric that fell more than 0.05
  --slices slices.json                           {"q1": "billing", ...}: per-slice aggregates

Examples:
  python3 retrieval_evaluator.py --qrels qrels.json --run my_run.json --k 3 5 10 -o eval.json
  python3 retrieval_evaluator.py --qrels qrels.json --corpus docs/ --queries queries.json \\
          --write-run bm25_run.json -o bm25_eval.json
"""
import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

TOKEN = re.compile(r"\w+", re.UNICODE)


# --- loading --------------------------------------------------------------------

def _read(path):
    return Path(path).read_text(encoding="utf-8")


def load_qrels(path):
    text = _read(path)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data = None
    qrels = {}
    if isinstance(data, dict):
        for qid, rel in data.items():
            if isinstance(rel, dict):
                qrels[str(qid)] = {str(d): float(g) for d, g in rel.items()}
            elif isinstance(rel, list):
                qrels[str(qid)] = {str(d): 1.0 for d in rel}
            else:
                qrels[str(qid)] = {str(rel): 1.0}
        return qrels
    for line in text.splitlines():  # TREC qrels: qid iter docid rel
        parts = line.split()
        if len(parts) >= 4:
            qrels.setdefault(parts[0], {})[parts[2]] = float(parts[3])
    if not qrels:
        raise ValueError(f"could not parse qrels: {path}")
    return qrels


def load_run(path):
    text = _read(path)
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            run = {}
            for qid, docs in data.items():
                ids = [d["doc_id"] if isinstance(d, dict) else d for d in docs]
                run[str(qid)] = [str(x) for x in ids]
            return run
    except json.JSONDecodeError:
        pass
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if lines and lines[0].lstrip().startswith("{"):
        run = {}
        for ln in lines:
            row = json.loads(ln)
            run[str(row["query_id"])] = [str(x) for x in row["doc_ids"]]
        return run
    ranked = defaultdict(list)  # TREC run: qid Q0 docid rank score tag
    for ln in lines:
        parts = ln.split()
        if len(parts) >= 4:
            ranked[parts[0]].append((int(parts[3]), parts[2]))
    if not ranked:
        raise ValueError(f"could not parse run: {path}")
    return {q: [d for _, d in sorted(v)] for q, v in ranked.items()}


def load_queries(path):
    data = json.loads(_read(path))
    if isinstance(data, dict):
        data = data.get("queries", data)
    if isinstance(data, dict):  # {"q1": "text"}
        return {str(k): str(v) for k, v in data.items()}
    return {str(q["id"]): str(q.get("text", q.get("query", ""))) for q in data}


def load_corpus(directory, extensions):
    docs = {}
    for p in sorted(Path(directory).rglob("*")):
        if p.is_file() and p.suffix.lower() in extensions:
            text = p.read_text(encoding="utf-8", errors="ignore")
            if text.strip():
                docs[p.stem] = text
    if not docs:
        raise ValueError(f"no documents in {directory}")
    return docs


# --- lexical baselines ---------------------------------------------------------------

def tokenize(text):
    return TOKEN.findall(text.lower())


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.k1, self.b = k1, b
        self.tf = {d: Counter(tokenize(t)) for d, t in docs.items()}
        self.len = {d: sum(c.values()) for d, c in self.tf.items()}
        self.avg = sum(self.len.values()) / max(len(self.len), 1)
        df = Counter()
        for c in self.tf.values():
            df.update(c.keys())
        n = len(self.tf)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query, k):
        q = tokenize(query)
        scores = {}
        for d, tf in self.tf.items():
            s = 0.0
            for t in q:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[d] / self.avg))
            if s > 0:
                scores[d] = s
        return [d for d, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k]]


class TFIDF:
    def __init__(self, docs):
        self.tf = {}
        df = Counter()
        for d, t in docs.items():
            c = Counter(tokenize(t))
            total = sum(c.values()) or 1
            self.tf[d] = {w: n / total for w, n in c.items()}
            df.update(c.keys())
        n = len(docs)
        self.idf = {w: math.log(n / f) for w, f in df.items()}

    def search(self, query, k):
        qtf = Counter(tokenize(query))
        qlen = sum(qtf.values()) or 1
        scores = {}
        for d, tf in self.tf.items():
            common = set(qtf) & set(tf)
            if not common:
                continue
            qv = [qtf[w] / qlen * self.idf[w] for w in common]
            dv = [tf[w] * self.idf[w] for w in common]
            qn, dn = math.sqrt(sum(x * x for x in qv)), math.sqrt(sum(x * x for x in dv))
            if qn and dn:
                scores[d] = sum(a * b for a, b in zip(qv, dv)) / (qn * dn)
        return [d for d, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k]]


# --- metrics ----------------------------------------------------------------------

def query_metrics(ranked, grades, ks):
    relevant = {d for d, g in grades.items() if g > 0}
    m = {}
    for k in ks:
        top = ranked[:k]
        hits = sum(1 for d in top if d in relevant)
        m[f"precision@{k}"] = hits / k
        m[f"recall@{k}"] = hits / len(relevant) if relevant else 0.0
        m[f"hit_rate@{k}"] = 1.0 if hits else 0.0
        dcg = sum(grades.get(d, 0.0) / math.log2(i + 2) for i, d in enumerate(top))
        ideal = sorted((g for g in grades.values() if g > 0), reverse=True)[:k]
        idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
        m[f"ndcg@{k}"] = dcg / idcg if idcg else 0.0
    rr, ap_hits, ap_sum = 0.0, 0, 0.0
    for i, d in enumerate(ranked):
        if d in relevant:
            if not rr:
                rr = 1.0 / (i + 1)
            ap_hits += 1
            ap_sum += ap_hits / (i + 1)
    m["reciprocal_rank"] = rr
    m["average_precision"] = ap_sum / len(relevant) if relevant else 0.0
    return m


def aggregate(rows):
    if not rows:
        return {}
    keys = rows[0]["metrics"].keys()
    agg = {}
    for key in keys:
        name = {"reciprocal_rank": "mrr", "average_precision": "map"}.get(key, key)
        agg[name] = round(sum(r["metrics"][key] for r in rows) / len(rows), 4)
    return agg


def evaluate(run, qrels, ks, queries=None, slices=None):
    rows, skipped = [], []
    for qid, grades in sorted(qrels.items()):
        if not any(g > 0 for g in grades.values()):
            skipped.append(qid)
            continue
        ranked = run.get(qid, [])
        rows.append({"query_id": qid, "query": (queries or {}).get(qid, ""), "retrieved": len(ranked),
                     "relevant": sum(1 for g in grades.values() if g > 0),
                     "top5": ranked[:5], "relevant_ids": sorted(d for d, g in grades.items() if g > 0),
                     "metrics": query_metrics(ranked, grades, ks)})
    result = {"query_count": len(rows), "skipped_no_relevant": skipped,
              "qrels_queries_missing_from_run": sorted(q for q in qrels if q not in run),
              "run_queries_without_qrels": sorted(set(run) - set(qrels)),
              "aggregate": aggregate(rows), "per_query": rows}
    if slices:
        groups = defaultdict(list)
        for r in rows:
            groups[slices.get(r["query_id"], "unsliced")].append(r)
        result["slices"] = {name: {"queries": len(g), **aggregate(g)} for name, g in sorted(groups.items())}
    result["failure_analysis"] = failures(rows, ks)
    result["recommendations"] = recommend(result["aggregate"], result["failure_analysis"], ks)
    return result


def failures(rows, ks):
    kp = 5 if 5 in ks else min(ks)
    kr = max(k for k in ks if k <= 10) if any(k <= 10 for k in ks) else min(ks)
    poor_p = [r for r in rows if r["metrics"][f"precision@{kp}"] < 0.2]
    poor_r = [r for r in rows if r["metrics"][f"recall@{kr}"] < 0.5]
    zero = [r for r in rows if r["retrieved"] == 0]
    first_miss = [r for r in rows if r["retrieved"] and r["metrics"]["reciprocal_rank"] == 0]
    lengths = defaultdict(list)
    for r in rows:
        if r["query"]:
            n = len(r["query"].split())
            lengths["short (<=3 words)" if n <= 3 else "medium (4-7)" if n <= 7 else "long (8+)"].append(
                r["metrics"][f"precision@{kp}"])
    trim = lambda rs: [{k: r[k] for k in ("query_id", "query", "top5", "relevant_ids")} for r in rs[:3]]
    return {
        f"poor_precision@{kp}_count": len(poor_p), f"poor_recall@{kr}_count": len(poor_r),
        "zero_result_count": len(zero), "relevant_never_retrieved_count": len(first_miss),
        "poor_precision_examples": trim(poor_p), "poor_recall_examples": trim(poor_r),
        f"precision@{kp}_by_query_length": {k: {"queries": len(v), "mean": round(sum(v) / len(v), 4)}
                                            for k, v in sorted(lengths.items())},
    }


def recommend(agg, fa, ks):
    rec = []
    kmax = max(ks)
    p1 = agg.get("precision@1", agg.get(f"precision@{min(ks)}", 0))
    if agg.get("mrr", 0) < 0.4 or p1 < 0.3:
        rec.append("Ranking: the first relevant result appears late. Add a cross-encoder rerank over the top 20-50 candidates.")
    small = [k for k in ks if k < kmax]
    if small and agg.get(f"recall@{kmax}", 0) - agg.get(f"recall@{max(small)}", 0) > 0.2:
        rec.append(f"Depth: many relevant documents sit between rank {max(small)} and {kmax}. Rerank a deeper candidate list or pass more context.")
    if agg.get(f"recall@{kmax}", 0) < 0.5:
        rec.append("Recall: relevant documents are missing entirely. Check chunking, try hybrid (dense + BM25) retrieval, or query expansion (multi-query, HyDE).")
    if fa["zero_result_count"]:
        rec.append(f"Coverage: {fa['zero_result_count']} queries returned nothing. Check for missing content, filters that drop everything, or vocabulary mismatch.")
    if not rec:
        rec.append("No obvious failure pattern. Change one variable at a time and compare against this run with --baseline-eval.")
    return rec


# --- gates ----------------------------------------------------------------------

def check_gates(agg, mins, baseline, max_drop):
    failed, checks = [], []
    for spec in mins or []:
        metric, _, value = spec.partition("=")
        metric, floor = metric.strip(), float(value)
        actual = agg.get(metric)
        ok = actual is not None and actual >= floor
        checks.append({"metric": metric, "floor": floor, "actual": actual, "pass": ok})
        if not ok:
            failed.append(f"{metric}={actual} below floor {floor}")
    deltas = {}
    if baseline is not None:
        for metric, prev in baseline.items():
            if metric in agg:
                d = round(agg[metric] - prev, 4)
                deltas[metric] = d
                if d < -max_drop:
                    failed.append(f"{metric} dropped {d:+.4f} vs baseline (allowed -{max_drop})")
    return {"checks": checks, "baseline_deltas": deltas, "failed": failed, "pass": not failed}


def main(argv=None):
    p = argparse.ArgumentParser(description="Score a retriever's ranked output with IR metrics.")
    p.add_argument("--qrels", required=True, help="relevance judgments (JSON or TREC)")
    p.add_argument("--run", help="your retriever's ranked output (JSON, JSONL or TREC)")
    p.add_argument("--corpus", help="folder for the built-in lexical baseline")
    p.add_argument("--queries", help="queries JSON (required with --corpus)")
    p.add_argument("--baseline-retriever", choices=["bm25", "tfidf"], default="bm25")
    p.add_argument("--extensions", nargs="+", default=[".txt", ".md", ".markdown"])
    p.add_argument("--k", nargs="+", type=int, default=[1, 3, 5, 10])
    p.add_argument("--slices", help='JSON {"query_id": "slice name"}')
    p.add_argument("--min", action="append", metavar="METRIC=VALUE", help="absolute floor, repeatable")
    p.add_argument("--baseline-eval", help="earlier eval.json to compare against")
    p.add_argument("--max-drop", type=float, default=0.05, help="allowed drop per metric vs --baseline-eval")
    p.add_argument("--write-run", help="save the baseline retriever's run as JSON")
    p.add_argument("-o", "--output")
    a = p.parse_args(argv)
    try:
        qrels = load_qrels(a.qrels)
        queries = load_queries(a.queries) if a.queries else None
        ks = sorted(set(a.k))
        if a.run:
            run, source = load_run(a.run), f"run file {a.run}"
        elif a.corpus and queries:
            docs = load_corpus(a.corpus, [e.lower() for e in a.extensions])
            engine = BM25(docs) if a.baseline_retriever == "bm25" else TFIDF(docs)
            run = {qid: engine.search(text, max(ks)) for qid, text in queries.items()}
            source = f"lexical baseline ({a.baseline_retriever}) over {len(docs)} documents"
            if a.write_run:
                Path(a.write_run).write_text(json.dumps(run, indent=2, ensure_ascii=False))
        else:
            p.error("give --run, or --corpus together with --queries")
        slices = json.loads(_read(a.slices)) if a.slices else None
        result = evaluate(run, qrels, ks, queries, slices)
        baseline = json.loads(_read(a.baseline_eval))["aggregate"] if a.baseline_eval else None
    except (OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    result = {"source": source, "k_values": ks, **result}
    result["gate"] = check_gates(result["aggregate"], a.min, baseline, a.max_drop)
    if a.output:
        Path(a.output).write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Source: {source}")
    print(f"Queries scored: {result['query_count']} (skipped without relevant docs: {len(result['skipped_no_relevant'])}; "
          f"judged but missing from the run, scored as zero: {len(result['qrels_queries_missing_from_run'])})")
    for metric, value in result["aggregate"].items():
        delta = result["gate"]["baseline_deltas"].get(metric)
        print(f"  {metric:<16} {value:.4f}" + (f"  ({delta:+.4f} vs baseline)" if delta is not None else ""))
    for name, s in (result.get("slices") or {}).items():
        print(f"  slice {name}: {s}")
    print("Recommendations:")
    for r in result["recommendations"]:
        print(f"  - {r}")
    if result["gate"]["failed"]:
        print("GATE FAILED:")
        for f in result["gate"]["failed"]:
            print(f"  - {f}")
        return 2
    if a.min or a.baseline_eval:
        print("Gate passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
