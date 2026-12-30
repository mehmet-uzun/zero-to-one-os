# Disease vocabularies and cross-references (Mondo, Disease Ontology, MedGen, UniProt)

Resolve one disease to its identifiers in every other vocabulary, or to genes and phenotypes. Identity and cross-references only: a curated association strength or clinical actionability needs a different source (Open Targets, ClinVar, GenCC).

## Auth
None for all of these.

## Mondo through Monarch (the one-call cross-reference)

```
https://api.monarchinitiative.org/v3/api/search?q=melanoma&category=biolink:Disease&limit=3
https://api.monarchinitiative.org/v3/api/entity/MONDO:0005105
```
Each Mondo hit carries an `xref` array reaching almost every other disease vocabulary at once. Source example: `MONDO:0005105` (melanoma) lists DOID, EFO, HPO, ICD-O, MedGen, MeSH, NCIt, OncoTree, Orphanet, SNOMED CT and UMLS codes. When a task needs the same disease in a different vocabulary than the one in hand, try Mondo first. Phenotypes (HPO) come from the association endpoint of the same API. An obsolete Mondo CURIE returns an empty-looking record: check for a replacement term (the OLS4 term endpoint `https://www.ebi.ac.uk/ols4/api/ontologies/mondo/terms` shows deprecation) before concluding the disease has no data.

## Human Disease Ontology (DO)

`GET https://www.disease-ontology.org/api/metadata/DOID:1909/` returns definition, synonyms and cross-references; the same record gives the `is_a` parents. Use it when you already hold a DOID (for example from a Mondo `xref`) and need DO's own hierarchy, which Mondo does not expose.

## NCBI MedGen (genetic and rare conditions)

Through E-utilities with `db=medgen`: `esearch.fcgi?db=medgen&term=cystic+fibrosis&retmode=json`, then `esummary.fcgi?db=medgen&id=<uid>&retmode=json` for title, UMLS CUI (`concept_id`), definition, genes, inheritance and clinical features (HPO). Use it for genetic syndromes where genes and mode of inheritance are needed alongside the definition. Phrases MedGen cannot match are dropped silently: read the query translation in the esearch result.

## UniProt disease and keyword vocabularies

```
GET https://rest.uniprot.org/diseases/search?query=breast+cancer&size=5&format=json
GET https://rest.uniprot.org/diseases/DI-01559?format=json
GET https://rest.uniprot.org/keywords/search?query=zinc+finger&size=5&format=json
GET https://rest.uniprot.org/keywords/KW-0862?format=json
```
These are the controlled vocabularies UniProt uses to tag proteins (`DI-` and `KW-` identifiers), not a clinical coding system. Reach for them to map a term to a `DI-` or `KW-` ID before a UniProt query. Do not conflate similar names: `KW-0863` is the zinc-finger domain keyword and `KW-0862` is the zinc-binding ligand keyword. Responses give protein counts only, not the protein list.

## Failure modes

- Take every identifier from a response, never from memory.
- Two ontologies describing "the same" disease can differ in granularity; report the identifier and vocabulary you used.
- Shapes above come from the source tool contracts and were not re-run in this build.
