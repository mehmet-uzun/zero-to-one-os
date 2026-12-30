# NLM Clinical Table Search Service (term to standard code)

Fast autocomplete and normalization: turn a partial or informal clinical term into a standard name and code. A first step before a deeper lookup, not a destination. Never produce an RxCUI, ICD-10-CM code, UMLS CUI, HCPCS code or star-allele change from memory; resolve it here and quote what came back.

## Base URL
```
https://clinicaltables.nlm.nih.gov/api/<table>/v3/search
```

## Auth
None. No key.

## Parameters

| Parameter | Meaning |
|---|---|
| `terms` | Partial or full text (required). Prefix and substring match on the indexed term, not full semantic search |
| `maxList` | Rows to return (default 7; ask for up to 500) |
| `df` | Display fields, comma separated (the columns of slot 4) |
| `ef` | Extra fields, comma separated (returned in slot 3 as `{field: [value per row]}`) |
| `sf` | Fields searched |

Response is a JSON array: `[total_count, [codes], {extra fields}|null, [display rows]]`. `total_count` is what the server holds and can exceed the rows returned: raise `maxList` or state the truncation; never treat the returned count as the full match list.

## Tables

| Question | Table | Useful fields |
|---|---|---|
| Partial or informal drug name to prescribable display name and RxCUI | `rxterms` | `ef=STRENGTHS_AND_FORMS,RXCUIS` |
| Informal condition ("high blood pressure") to formal condition and ICD codes | `conditions` | `df=primary_name,consumer_name`, `ef=icd10cm_codes,term_icd9_code` |
| Disease mention to UMLS CUI | `disease_names` | the code slot is the CUI |
| Procedure or equipment description to HCPCS Level II code | `hcpcs` | `df=code,display` |
| Gene or partial star allele (CYP2D6, CYP2C19) to nucleotide and protein change | `star_alleles` | `df=allele,unused,nucleotide_change,alternate_name,protein_change` (second column is always empty) |
| Provider name to NPI, type, practice address | `npi_idv` (individuals) or `npi_org` (organizations) | `ef=name.full,NPI,provider_type,addr_practice.full` |
| Disease or code to ICD-10-CM | `icd10cm` | `sf=code,name`; exact code check: `sf=code&terms=E11.9` |
| Lab test, form, answer list | `loinc_items`, see [loinc.md](loinc.md) | |

## Examples (shapes from the source tool contracts; not re-run in this build)

```bash
# Partial drug name to RxCUI
curl -s --get "https://clinicaltables.nlm.nih.gov/api/rxterms/v3/search" \
  --data-urlencode 'terms=metfor' --data-urlencode 'ef=STRENGTHS_AND_FORMS,RXCUIS' --data-urlencode 'maxList=5'
# Informal condition to formal name and ICD-10-CM
curl -s --get "https://clinicaltables.nlm.nih.gov/api/conditions/v3/search" \
  --data-urlencode 'terms=high blood pressure' --data-urlencode 'df=primary_name,consumer_name' \
  --data-urlencode 'ef=icd10cm_codes,term_icd9_code'
# Name to ICD-10-CM code, then confirm one exact code
curl -s --get "https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search" \
  --data-urlencode 'terms=type 2 diabetes' --data-urlencode 'sf=code,name' --data-urlencode 'maxList=3'
```

## Failure modes

- Zero results: retry once with a shorter, more standard fragment (drop a qualifier) before saying nothing matches. A very colloquial or misspelled phrase can miss a formal synonym that exists.
- RxTerms is autocomplete on display names. To pin a stable identifier and the full classification of a drug, resolve the name through RxNorm ([rxnorm.md](rxnorm.md)).
- The ICD-10-CM table is the current US clinical modification only. Legacy ICD-9-CM and WHO ICD-11 need other sources ([ncit-evs.md](ncit-evs.md), ICD-11 API with an `ICD_CLIENT_ID` and `ICD_CLIENT_SECRET` the user manages).
- This job ends at "here is the standard name or code". Do not interpret dosing, clinical significance or billing eligibility.
- NPI rows describe public registry entries for providers; resolve identity only, and do not compile personal information across sources.
