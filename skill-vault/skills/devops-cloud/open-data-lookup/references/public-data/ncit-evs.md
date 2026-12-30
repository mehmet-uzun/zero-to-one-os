# NCI Thesaurus, NCI EVS terminologies and the NCI Drug Dictionary

Cancer-focused concept codes, hierarchy and cross-vocabulary maps, plus cancer drug aliases.

## Base URLs
```
https://api-evsrest.nci.nih.gov/api/v1          (NCI EVS REST: NCIt and other terminologies)
https://webapis.cancer.gov/drugdictionary/v1    (NCI Drug Dictionary)
```

## Auth
None.

## NCI Thesaurus (NCIt)

NCIt covers cancer diseases, drugs, anatomy, genes and processes (Trastuzumab and Apoptosis are NCIt concepts too).

| Need | Request |
|---|---|
| Term to concept codes | `GET /concept/ncit/search?term=immunotherapy&include=minimal&pageSize=5` |
| Definition, synonyms (tagged by source), properties incl. `UMLS_CUI` | `GET /concept/ncit/C4872?include=summary` |
| Narrower concepts | `GET /concept/ncit/C4872/children` |
| Broader concepts, drug-class parents | `GET /concept/ncit/C4872/parents` |
| Codes in other vocabularies (MedDRA, SNOMED, GDC, ICD) | `GET /concept/ncit/C4872?include=maps` |

The concept call never returns cross-vocabulary codes; only `include=maps` does. Navigate with children and parents rather than guessing hierarchy from a name. Example from the source: `C4872` is "Breast Carcinoma", whose maps include a MedDRA code and a GDC code.

## Other NCI EVS terminologies (not NCIt)

`GET /concept/{terminology}/search?term=...` and `GET /concept/{terminology}/{code}` with `ctcae5` or `ctcae6` (adverse-event grading), `icd9cm` (legacy US diagnoses), `radlex` (radiology), `ndfrt` or `medrt` (drug reference), `canmed`. Example: `ctcae5` with term "neutropenia" returns `C143481` (Febrile neutropenia); `icd9cm` with "diabetes" returns `250` and `250.3`. Use `icd9cm` for records that predate ICD-10-CM. MedDRA is listed in the metadata but is licensed and answers 403: do not work around it.

## NCI Drug Dictionary

| Need | Request |
|---|---|
| Brand, code name or chemical name to entries | `GET /Drugs/search?query=pembrolizumab&matchType=Contains` |
| Full alias set by term id (code names, brand names, CAS and NSC numbers) | `GET /Drugs/{term_id}` |

Use it for oncology-specific alias types (NSC numbers); RxNorm ([rxnorm.md](rxnorm.md)) is the general US drug-identity standard.

## Failure modes

- Codes (`C4872`) come only from a response, never from memory.
- Page results: read the reported total and say when more exist than were fetched.
- All shapes above come from the source tool contracts and were not re-run in this build.
