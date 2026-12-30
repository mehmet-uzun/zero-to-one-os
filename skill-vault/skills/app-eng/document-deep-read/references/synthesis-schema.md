# Multi-source synthesis schema

Shared schema for combining several sources or several upstream findings into one analysis. Used by document-deep-read (synthesis mode) and referenced by the deep-research workflow's synthesis step. Keep a single copy: other components point to this file instead of copying it. The deep-research workflow cannot read plugin files from its script, so its synthesis prompt lists these field names inline and adds two extensions: a top-level `hypotheses` array and a `tier` field on each evidence item. Change field names here and in that prompt together.

## Procedure

1. **Inventory inputs.** List every source or findings file with its type. Name any expected input that is missing in `missing_inputs` and continue; never block the synthesis on one absent input. If there are no inputs at all, stop and ask where they are.
2. **Extract per source.** Major claims, evidence items and data, citations as given, confidence signals (explicit ratings or hedging), and the source's own quality rating (below). Flag claims with sparse or low-confidence support.
3. **Integrate across sources.** Group findings by theme; merge near-duplicate claims while keeping every originating source; surface direct contradictions; weigh evidence: peer-reviewed or primary records over technical documentation, over general web content, over unverified claims.
4. **Write the summary first** (2-3 paragraphs: major themes, key contradictions, most actionable conclusions), then the full JSON.
5. **Run the checklist** at the end of this file.

Principles: do not cherry-pick; keep complexity and contradictions visible; attribute every claim; state confidence explicitly; name coverage gaps.

## Source quality rating

| Dimension | High | Medium | Low |
|---|---|---|---|
| Credibility | Peer-reviewed, established author or primary record | Reputable outlet, known author | Unknown author, no review |
| Evidence | Large sample, rigorous method | Moderate data, sound approach | Anecdote, opinion, no data |
| Recency | Within 2 years | 2-5 years | Older than 5 years (judge by field speed) |
| Objectivity | No conflicts, balanced | Disclosed minor affiliations | Funded by an interested party, one-sided |

Four highs: cite with confidence. Two or more mediums: cite with caveats. Two or more lows: verify independently before relying on it. Undated sources lose a level on recency.

## Comparison matrix (2-5 sources)

```markdown
| Dimension | Source A | Source B | Source C |
|---|---|---|---|
| Central thesis | | | |
| Methodology | | | |
| Key finding | | | |
| Sample or scope | | | |
| Quality (C/E/R/O) | H/M/H/H | | |
| Date | | | |
```

One column per source, none skipped; one row per dimension.

## JSON

```json
{
  "synthesis_metadata": {
    "inputs_included": ["<source or findings file>"],
    "missing_inputs": [],
    "total_sources": 0,
    "approach": "thematic | chronological | comparative"
  },
  "major_themes": [
    {
      "theme": "...",
      "description": "...",
      "supporting_evidence": [
        {"source": "<id or file>", "location": "<page, section>", "key_point": "...",
         "citation": "...", "confidence": "high | medium | low"}
      ],
      "consensus_level": "strong | moderate | weak | disputed | single_source"
    }
  ],
  "unique_insights": [
    {"insight": "...", "source": "...", "significance": "...", "citation": "..."}
  ],
  "contradictions": [
    {
      "topic": "...",
      "viewpoint_1": {"claim": "...", "sources": ["..."], "strength": "..."},
      "viewpoint_2": {"claim": "...", "sources": ["..."], "strength": "..."},
      "resolution": "<explanation, e.g. different populations or periods> | requires_further_research"
    }
  ],
  "evidence_assessment": {
    "strongest_findings": [],
    "moderate_confidence": [],
    "weak_evidence": [],
    "speculative": []
  },
  "knowledge_gaps": [
    {"gap": "...", "importance": "...", "suggested_next_step": "..."}
  ],
  "all_citations": [
    {"id": "[1]", "full_citation": "...", "type": "academic | report | web | document", "used_for": ["<theme>"]}
  ],
  "synthesis_summary": "<same text as the summary>"
}
```

## Checklist

1. Every major theme has at least two supporting evidence items, or its `consensus_level` is `single_source`.
2. Every citation used in a theme appears in `all_citations`.
3. Every contradiction has a `resolution` (`requires_further_research` is allowed).
4. `knowledge_gaps` is not empty when any input was missing or any sub-topic was thinly covered.
5. `missing_inputs` lists every absent expected input (`[]` only when all were present).
6. Counts reconcile: the number of distinct citations equals the bibliography length.
