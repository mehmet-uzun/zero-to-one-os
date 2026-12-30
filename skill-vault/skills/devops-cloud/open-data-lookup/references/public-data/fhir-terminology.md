# FHIR terminology server (SNOMED CT, LOINC, RxNorm lookup) and BioPortal text annotation

## FHIR terminology service

```
https://tx.fhir.org/r4
```
HL7's public FHIR R4 terminology server; no key. The best HTTP route here to SNOMED CT code lookup and hierarchy expansion.

| Need | Request |
|---|---|
| Code to display name and synonyms | `GET /CodeSystem/$lookup?system=http://snomed.info/sct&code=22298006` (returns "Myocardial infarction") |
| All subtypes of a concept (subsumption) | `GET /ValueSet/$expand?url=http://snomed.info/sct?fhir_vs=isa/22298006&count=50` |
| Other systems | `system=http://loinc.org`, `http://www.nlm.nih.gov/research/umls/rxnorm`, `http://hl7.org/fhir/sid/icd-10-cm`, `http://unitsofmeasure.org` |

URL-encode the `url` parameter and the `$` with `curl --get --data-urlencode`. `$lookup` returns a FHIR `Parameters` resource (read `parameter[]` entries `display` and `designation`). For LOINC, RxNorm and ICD-10-CM the dedicated references ([loinc.md](loinc.md), [rxnorm.md](rxnorm.md), [clinical-tables.md](clinical-tables.md)) are richer; use this server mainly for SNOMED CT. An `OperationOutcome` with HTTP 200 or 4xx is a failure even when the body parses.

## BioPortal (900+ ontologies, text annotation)

```
https://data.bioontology.org
```
Requires the user's own API key (free account at bioontology.org), sent as `apikey` or in an `Authorization: apikey token=<key>` header. Read the key from a named environment variable (for example `BIOPORTAL_API_KEY`); never load a whole `.env`, never echo the key, and never use a key found in someone else's code or repository.

| Need | Request |
|---|---|
| Term across ontologies | `GET /search?q=hypertension&ontologies=DOID,RXNORM` |
| One concept | `GET /ontologies/{ontology}/classes/{url-encoded concept IRI}` (needs the full IRI from a search result, not a bare ID) |
| Hierarchy | the same class path plus `/parents`, `/children` or `/ancestors` |
| Concept mentions in free text | `GET /annotator?text=<text>&ontologies=DOID,RXNORM` |

The annotator is the one capability here that extracts concepts from a sentence or note. Source example: "Patient presents with hypertension and type 2 diabetes mellitus, prescribed metformin." found `DOID_10763` (hypertension) and RxNorm `6809` for metformin, the same RXCUI RxNorm returns. Route a single bare term to the more specific reference instead.

WARNING (external data): free text sent to the annotator leaves this machine for a third-party service. Never send patient text or other personal data; strip identifiers and ask the user first when the text is a clinical note.

## Failure modes

- Shapes above come from the source tool contracts and were not re-run in this build.
- Annotation matches carry offsets and a match type (`PREF` or `SYN`): a synonym match can be a false positive; show the matched span.
