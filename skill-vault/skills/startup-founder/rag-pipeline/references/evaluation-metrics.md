# RAG evaluation metrics

A RAG design without measured numbers is a hypothesis. Measure retrieval first (cheap, deterministic), then generation (needs a judge), then end-to-end.

## 1. Retrieval metrics (computed by `scripts/retrieval_evaluator.py`)

| Metric | Formula | Reads as | Typical floor (set per use case) |
|---|---|---|---|
| precision@k | relevant in top k / k | how much of the context is noise | p@1 > 0.7, p@5 > 0.5 for multi-answer corpora; p@5 >= 0.8 when one strong source per query is expected |
| recall@k | relevant in top k / all relevant | whether the answer can be found at all | r@10 > 0.8, r@20 > 0.9 |
| hit_rate@k | 1 if any relevant in top k | "did we get at least one" | close to recall@k for single-answer queries |
| MRR | mean of 1 / rank of the first relevant | how fast the first good hit appears | > 0.6 good, > 0.8 excellent |
| MAP | mean average precision over all relevant | ranking quality across all relevant docs | compare runs, no absolute floor |
| NDCG@k | DCG@k / ideal DCG@k, gain = grade, discount = log2(rank + 1) | position-aware, uses graded judgments | > 0.7 at k=5, > 0.6 at k=10 |

Rules of thumb:

- Precision@k uses k as the denominator even when fewer than k documents come back; returning less is not rewarded.
- A query that is judged but missing from the run scores zero on every metric. The evaluator reports these separately; never drop them.
- Recall@k is the metric that limits the generator: a document that was not retrieved cannot be cited. Optimize recall@candidates first, then precision@final with a reranker.
- Compare every dense or hybrid setup against the lexical baseline (`--corpus --queries`, BM25). A dense retriever that does not beat BM25 on your queries is not earning its cost.
- Measure the marginal contribution of every stage (hybrid, rerank, query expansion) against the stage before it, on the same qrels.

## 2. Generation metrics (need a judge: human or calibrated LLM)

| Metric | Question | How | Typical floor |
|---|---|---|---|
| Faithfulness | Is every claim in the answer supported by the retrieved context? | split the answer into claims, check each against the context (entailment or judge) | > 0.95 factual systems, > 0.85 general |
| Answer relevance | Does the answer address the question? | judge or embedding similarity question-answer | > 0.8 |
| Context relevance | Is the retrieved context about the question? | score each chunk, average over top 5 | > 0.7 |
| Context precision | Share of retrieved sentences that matter | sentence-level labels | > 0.6 |
| Context recall | Are all facts needed for the reference answer in the context? | reference answer facts vs context | > 0.8 |

Faithfulness as a function (claims supported / claims made):

```python
def faithfulness(claims, context, is_supported):
    """claims: list of atomic statements from the answer; is_supported(claim, context) -> bool"""
    return sum(is_supported(c, context) for c in claims) / len(claims) if claims else 0.0
```

One evaluation loop that keeps retrieval and generation numbers together, so a regression can be located:

```python
def evaluate_case(question, relevant_ids, retrieve, generate, judge):
    docs = retrieve(question)                       # ranked list of (doc_id, text)
    ids = [d for d, _ in docs]
    hits = len(set(ids) & set(relevant_ids))
    answer = generate(question, docs)
    q = judge(question=question, answer=answer, context=docs)  # returns faithfulness, relevance in 0..1
    return {"retrieval_precision": hits / len(ids) if ids else 0.0,
            "retrieval_recall": hits / len(relevant_ids) if relevant_ids else 0.0,
            "faithfulness": q["faithfulness"], "answer_relevance": q["relevance"]}
```

LLM-as-judge rules: use a rubric with explicit criteria per score, penalize verbosity explicitly, and check judge agreement with human labels on a sample (aim for 85%+) before trusting it. Building and calibrating judges in depth belongs to the eval-harness skill.

## 3. Insufficient-context behavior

Test that the system says it cannot answer when the context does not contain the answer: include no-answer queries in the set and score "declined correctly" as a metric. A pipeline that always answers is a hallucination generator under low recall.

## 4. The labelled query set

- 100+ real queries for a first read; 1000+ for robust comparisons. Pull them from logs where possible; synthetic queries from the documents themselves overstate recall.
- Stratify by query type (factual, keyword or identifier lookup, conversational, multi-hop, no-answer) and by language or tenant when those matter. Pass the strata with `--slices` so a regression in one slice is not averaged away.
- Judge relevance per document id; grades (0-3) make NDCG meaningful. Use more than one annotator on a sample and resolve disagreements.
- Freeze a version of the set (file hash in the eval output) and keep a hold-out part that is never used for tuning.

## 5. Statistical care

- Differences of one or two queries are noise on small sets. Repeat with a larger set or report a bootstrap confidence interval before declaring a win.
- When comparing several variants, correct for multiple comparisons or confirm the winner on the hold-out set.
- Keep the test set representative of production: refresh it from recent logs and watch for drift as the corpus grows.

## 6. Regression gate in CI

```bash
python3 scripts/retrieval_evaluator.py --qrels qrels.json --run run.json --k 1 5 10 \
  --slices slices.json --min recall@10=0.85 --min precision@5=0.8 \
  --baseline-eval baseline_eval.json --max-drop 0.05 -o eval.json
# exit 0 = pass, 2 = a floor or the allowed drop was violated, 1 = input error
```

Fail the build when any metric drops more than 5 points below the frozen baseline. Re-run monthly on a production sample: retrieval quality drifts as the corpus grows or goes stale.

## 7. Online signals (after launch)

Latency p50/p95/p99, error rate, zero-result rate, user feedback, task completion. A/B tests need randomized assignment, enough users per arm, and a run of 1-4 weeks; report effect sizes, not only p-values.
