# Search playbook

Load this file during steps 2-10 of the skill. It covers index choice, query syntax traps, frameworks, the depth-tier budget, screening and the audit tables.

## 1. Pick indexes by domain

Run the core pair plus the matching domain row. Typically 2-4 indexes; firing every index is slow and noisy.

| Topic signal | Indexes | Why |
|---|---|---|
| Always (core) | OpenAlex (cross-field graph, citation counts), Crossref (DOI registry) | Broad recall and authoritative DOI metadata |
| Biomedical, clinical, gene/drug/disease | PubMed, Europe PMC | MeSH-indexed journals; Europe PMC adds preprints with `SRC:PPR` |
| CS, ML, math, physics, quantitative biology | arXiv, DBLP | Preprints and CS bibliography often missing from PubMed |
| High-energy physics, astro | INSPIRE | Specialist index |
| Hard-to-find, open access | CORE, DOAJ | Aggregators; CORE rate-limits without a key, treat as best effort |
| Citation graph, short summaries | Semantic Scholar | Often returns 429 without a key: retry once, then drop it and note the gap |

Papers found in several indexes are usually more central; keep the list of indexes per paper.

## 2. Query syntax traps

| Index | Trap | Do instead |
|---|---|---|
| All | Long natural-language queries return zero or noise | 2-3 core keywords; move field, "recent", "in X" into filters |
| All | Guessing an acronym expansion | Use only terms from the user or from earlier results |
| arXiv | Unquoted space-separated terms are ANDed, so adding synonyms narrows results | Quote phrases (`all:"diffusion models"`), join synonyms with explicit `OR`, narrow with `cat:cs.CV` |
| arXiv | Date filter uses the first-version submission date | Expect revised-but-older papers to drop out of a dated query |
| arXiv | IDs carry version suffixes (`1706.03762v5`) | Strip the suffix before deduplicating |
| PubMed | Free text maps to MeSH unpredictably | Use field tags: `[tiab]`, `[ti]`, `[au]`, `[mh]` |
| PubMed | esummary has no citation counts | Take citation counts from OpenAlex or Crossref |
| OpenAlex | A wrong parameter name silently returns unfiltered results | `search=` for keywords; filters as `filter=from_publication_date:YYYY-MM-DD,type:review` |
| Europe PMC | Preprints are excluded by default | Append `SRC:PPR` for preprints |
| Any | Retrying the identical query and window after an empty result | Report the empty result; change one concrete term only within the follow-up budget |

## 3. Fallback endpoints

Use these only when the open-data-lookup method is unavailable. All are keyless GET requests; keep at least 1 second between calls to the same host.

```
OpenAlex   https://api.openalex.org/works?search=<q>&per-page=20&filter=from_publication_date:2021-01-01
Crossref   https://api.crossref.org/works?query.bibliographic=<q>&rows=20&filter=from-pub-date:2021-01-01
PubMed     https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=<q>&retmode=json&retmax=20&sort=relevance
           then esummary.fcgi?db=pubmed&id=<pmid,pmid>&retmode=json   (<= 3 requests/second)
arXiv      http://export.arxiv.org/api/query?search_query=all:"<phrase>"+AND+cat:<cat>&max_results=20&sortBy=relevance
           date range: +AND+submittedDate:[YYYYMMDD0000+TO+YYYYMMDD2359]   (Atom XML, not JSON)
Europe PMC https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=<q>&format=json&pageSize=20
```

OpenAlex accepts an optional `mailto=` contact parameter for its faster pool; leave it out unless the user supplies an address.

Sort by relevance. Use recency sorting only when the user explicitly wants chronological order; for "recent" keep relevance and add a from-date.

## 4. Frameworks and sub-areas

| Framework | Fits | Components |
|---|---|---|
| PICO | Clinical and quantitative-outcome questions | Population, Intervention, Comparison, Outcome |
| SPIDER | Qualitative, experience, perception questions | Sample, Phenomenon of interest, Design, Evaluation, Research type |
| Decomposition | Technology, method and system questions | Problem, Solution, Evaluation, Limitations |
| Hybrid | Genuinely cross-disciplinary questions only | Components picked from the above |

Signals in the research question:

| Signal | Suggests |
|---|---|
| "compared to", "versus", "better than"; treatment, drug, therapy | PICO |
| experience, perception, meaning, lived; interview, ethnography, qualitative | SPIDER |
| system, model, algorithm, architecture; benchmark, evaluation, metric | Decomposition |
| Strong signals from two frameworks | Hybrid |
| No strong signal | PICO, but say why |

Rules:
- One sub-area per component, plus one cross-cutting sub-area, for 4-5 in total.
- If 3 of 5 components do not map naturally, the framework is wrong: switch rather than force it.
- If the user overrides a high-confidence recommendation, push back once, then follow the user.

Generic example (Decomposition): "How are retrieval-augmented systems evaluated for question answering?"

| Component | Mapping | Sub-area search |
|---|---|---|
| Problem | Factual accuracy and traceability in QA | "question answering hallucination" |
| Solution | Retriever plus generator architectures | "retrieval augmented generation" |
| Evaluation | Benchmarks and metrics | "RAG evaluation benchmark" |
| Limitations | Retrieval failure, latency | "retrieval failure analysis" |
| Cross-cutting | Human versus automatic judgement | "LLM judge agreement" |

## 5. Depth tiers

Results are about 20 per query per index; deduplication usually removes 30-50%.

| Tier | Searches | Allocation | Use when |
|---|---|---|---|
| Quick | 5 | 5 sub-area | Fast orientation, narrow topic. Audit note: "review and era-gated searches omitted; foundational work may be thin" |
| Standard (default) | 10 | 5 sub-area, 2 review-filtered (top 2 sub-areas), 2 era-gated (top sub-area: older and newer), 1 follow-up on the highest-cited paper (its key terms, from its publication year + 1) | Some familiarity, wants depth |
| Deep | 20 | 5 sub-area, 5 review-filtered, 4 era-gated (top 2 sub-areas), 3 follow-ups on the top 3 by citations per year, 3 spare for surprising threads | Field is new to the user, comprehensive orientation |

- Era-gated searches stay inside the locked date window. If the window is shorter than about 5 years, replace them with sub-area searches.
- The tier is a ceiling. Stop early when 2 consecutive searches add no new unique papers; never add "just one more" beyond the tier.
- Snowball rounds (citation graph from anchors) come out of the difficulty-based follow-up budget: difficulty 1-3 gives 0 rounds, 4-7 gives 1, 8-10 gives 2.

## 6. Rate limits and failures

| Event | Action |
|---|---|
| Calls to one index | Sequential, at least 1 second apart; different indexes may run concurrently |
| HTTP error or 429 | Honor `Retry-After` if present, otherwise wait 3 s and retry once; log the outcome |
| Same index fails twice | Mark it partial, continue with the others, name the gap in the report |
| 3 consecutive failures across indexes | Stop searching, report what was collected, ask how to proceed |
| Search returns 0 | Record it; "niche terminology or a genuine gap"; never fill it from memory |
| Sub-area under 5 papers | Flag as thin in the audit and suggest manual supplementation |

## 7. Screening

Stages: title, then abstract, then full text. Record every exclusion with one reason:

- wrong population or sample
- wrong intervention, exposure or method
- wrong outcome or metric
- not primary research (when primary evidence is required)
- duplicate
- full text unavailable
- outside the date window
- below the relevance threshold

Flow block for the report:

```
Records identified: N (index A: a, index B: b, snowball: c)
Duplicates removed: d
Screened on title and abstract: s, excluded e1 (reason: count, ...)
Full text assessed: f, excluded e2 (reason: count, ...)
Included: i
```

## 8. Search log

Keep one row per search, in order, including empty and failed searches.

```markdown
| # | Date | Index | Kind | Sub-area | Query | Filters | Returned | Status |
|---|---|---|---|---|---|---|---:|---|
| 1 | 2026-05-11 | OpenAlex | recon | - | `graph neural networks` | from 2021-01-01 | 20 | ok |
```
