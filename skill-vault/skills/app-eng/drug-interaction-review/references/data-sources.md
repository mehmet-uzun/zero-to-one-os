# Data sources

All sources are public. Query with drug and gene names only.

| Need | Source | Notes |
|---|---|---|
| Label sections (boxed warning, contraindications, interactions) | Public drug label repositories and regulator label APIs | Highest evidence tier; check label date |
| Metabolism and mechanism | Chemistry and bioactivity databases, regulator clinical pharmacology reviews | Enzyme roles, prodrug status |
| Interaction records | Curated interaction databases (some paid), label interaction sections | Free alternative: label text plus the local script |
| Transporter and enzyme tables | Regulator drug-interaction tables for clinical studies | Lists of index substrates, inhibitors, inducers |
| Pharmacogenomic guidelines and annotations | Clinical pharmacogenetics guideline consortia, pharmacogenomic knowledge bases, regulator biomarker table | Optional API key for some variant resources via environment variable |
| Literature | PubMed | Prefer meta-analyses, then trials, cohorts, case reports |
| Drug class membership | Public drug-class vocabularies | Useful for class-wide enzyme notes |

## Optional MCP tool families (tooluniverse)
When the server is attached, families for label sections, chemistry/mechanism, interaction lookup, guideline retrieval, gene and drug annotation, biomarker listing, and literature are available. Parameter gotchas seen in practice:
- Guideline retrieval accepts either a numeric guideline id or a drug name; never pass the id as a string.
- Dosing-guideline lookups need the knowledge-base accession of the guideline, not the older numeric id.
- Clinical-annotation lookups need an annotation id found through a variant search; they cannot be queried by gene or drug.
- Regulatory biomarker listing defaults to 10 rows; request a large limit for complete coverage.
- Drug names are case-sensitive in some tools (lowercase).
- Gene arguments are arrays in some tools, strings in others.
- Label set identifiers are passed as `setid`, not `set_id`.
- A not-found response for a boxed warning is normal and means none exists.

If no MCP is attached, use the local script, the public label text, and PubMed, and say that database coverage was limited.
