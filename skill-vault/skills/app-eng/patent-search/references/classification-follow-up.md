# Classification follow-up

Keyword search alone misses art that describes the same idea in different words: another era ("expert system" for today's "machine learning"), another field ("channel" vs "data path"), or deliberately unusual wording chosen to broaden claims. Patent classification codes bridge that gap because examiners assign them by concept, not vocabulary.

## Systems

| System | Notes |
|---|---|
| CPC (Cooperative Patent Classification) | Most granular (roughly 250,000 groups), used by the major offices since 2013. Prefer it when available. |
| IPC (International Patent Classification) | Coarser (roughly 75,000 groups); fallback for older documents and offices that do not use CPC. |

Both are hierarchical, for example `G06N` (computing based on specific models) > `G06N3/00` (biological models) > `G06N3/04` (architecture) > `G06N3/045` (combinations of networks).

## Procedure (after the first keyword round)

1. Read the classification fields of the top 5 hits.
2. Tally: a class shared by 3 or more of the top 5 is dominant. If hits are spread, use the most frequent class across the top 10. If still spread, take the top 2 classes.
3. Use the most specific class that at least two top hits share (`G06N3/045`, not `G06N`).
4. Run one query per dominant class: the same keywords (or a broader concept) restricted to that class, with the scenario's date and status filters.
5. Merge, resolve families, deduplicate, re-rank. Record in the search log that the follow-up ran and which classes were used.
6. Report the dominant classes (landscape section, or closest-art section for novelty).

Expect 2-5 additional relevant hits per follow-up, often the vocabulary-mismatch cases.

## Examples of what it catches

| Keyword search | Class-restricted search adds |
|---|---|
| "AI medical diagnosis" (recent ML filings) | Older decision-support and expert-system art in the medical-informatics diagnosis class |
| "3D printing polymer" | Older stereolithography resin art in the additive-manufacturing materials class |
| "recommendation algorithm" | Older preference-matching and user-modelling art in the recommender class |

## Why it matters per scenario

- Novelty: a missed class-adjacent reference is a false "novel" that an examiner later finds.
- FTO: a missed in-force patent worded differently is false confidence before launch.
- Invalidity: the knock-out art may use entirely different wording.
- Landscape and diligence: classes show the technology lineage and whether a portfolio sits in the core business.

## Anti-patterns

- Skipping the follow-up to save one query: it has the best signal per query in the plan.
- Taking the class of the top-1 hit only: it may be an outlier.
- Treating CPC and IPC codes as interchangeable.
- Running a whole subclass (`G06N`) with no keywords: too broad to review.
