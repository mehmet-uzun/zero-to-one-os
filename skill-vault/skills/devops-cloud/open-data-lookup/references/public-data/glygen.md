# GlyGen (glycans and protein glycosylation)

Glycan structures (GlyTouCan accessions), glycoprotein glycosylation profiles (UniProt accessions) and site-level detail. Glycan composition, mass and site positions are exact data: resolve them here, never from memory.

## Base URL
```
https://api.glygen.org
```

## Auth
None. All calls are **POST with a JSON body** (use `curl -X POST -H 'Content-Type: application/json' -d ...`, not a GET-only fetch tool).

## Endpoints

| Need | Request |
|---|---|
| One glycan (composition array, mass, WURCS and IUPAC notation, species) | `POST /glycan/detail/{glytoucan_ac}/` with body `{}` (example accession `G17689DH`) |
| Glycans by mass, monosaccharide count or type | two steps: `POST /glycan/search/` with `{"mass": {"min": ..., "max": ...}, "number_monosaccharides": {"min": ..., "max": ...}, "glycan_type": "N-linked"}` returns a `list_id`; then `POST /glycan/list/` with `{"id": "<list_id>", "offset": 1, "limit": 20, "sort": "hit_score", "order": "desc"}` |
| One glycoprotein (site count, positions, residues, attached glycans, diseases) | `POST /protein/detail/{uniprot_ac}/` with body `{}` |
| Glycoproteins by organism, gene, type, evidence | `POST /protein/search/` with `{"organism": {"id": 9606}, "gene_name": "...", "glycosylation_evidence": "reported", ...}` then `POST /protein/list/` as above |
| One glycosylation site (flanking sequence, attached glycan, co-located variants) | `POST /site/detail/{site_id}/` with `{}`, where `site_id` is `<uniprot_ac>.<start>.<end>` and the canonical isoform often needs a `-1` suffix (`P14210-1.294.294`); confirm the exact form from the protein response |

Search filters combine with AND; at least one is required. The organism filter takes an NCBI taxonomy ID in its `id` field (9606 human, 10090 mouse). Read `total_results` and page with `offset` (the offset is 1-based) when it exceeds the page.

## Failure modes

- Inputs are accessions: a gene symbol must be resolved to a UniProt accession first (the protein search accepts a gene name filter only to confirm a protein is glycosylated at all).
- The per-site list in the protein response is often enough; call the site endpoint only for flanking sequence or variant detail.
- Non-glycan modifications (phosphorylation and the like) and 3D structure are other sources.
- Shapes above come from the source tool contracts and were not re-run in this build.
