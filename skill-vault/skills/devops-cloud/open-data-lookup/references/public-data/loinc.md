# LOINC (via NLM Clinical Tables)

Standard codes for lab tests, vital signs, clinical observations and instruments. Distinct from ICD (diagnoses) and RxNorm (drugs).

## Base URL
```
https://clinicaltables.nlm.nih.gov/api/loinc_items/v3/search
```

## Auth
None.

## Requests

| Need | Parameters |
|---|---|
| Lab test or observation name to code | `terms=hemoglobin A1c`, `df=LOINC_NUM,LONG_COMMON_NAME,COMPONENT`, `maxList=10`, `excludeCopyrighted=true` |
| One code in detail | `terms=4548-4` with `df=LOINC_NUM,LONG_COMMON_NAME,COMPONENT,SHORTNAME,PROPERTY` |
| Permissible coded answers of an observation | `terms=883-9`, `ef=AnswerLists,datatype` |
| Whole instrument (PHQ-9, GAD-7, MMSE, panels) | `terms=PHQ-9`, `type=form` |

```bash
curl -s --get "https://clinicaltables.nlm.nih.gov/api/loinc_items/v3/search" \
  --data-urlencode 'terms=hemoglobin A1c' --data-urlencode 'df=LOINC_NUM,LONG_COMMON_NAME,COMPONENT' \
  --data-urlencode 'maxList=3' --data-urlencode 'excludeCopyrighted=true'
```
Response layout as in [clinical-tables.md](clinical-tables.md). Example from the source: `4548-4` is "Hemoglobin A1c/Hemoglobin.total in Blood"; `883-9` (ABO group) has datatype `CNE` and four coded answers (Group A, B, O, AB).

## Failure modes

- **Unpublished fields are not empty facts.** This index does not carry `SYSTEM` (specimen), `SCALE_TYP`, `CLASS`, `METHOD_TYP`, `TIME_ASPCT`, `STATUS` or `COMMON_TEST_RANK`: they come back as empty strings for every code. An empty `SYSTEM` means "not published in this source", not "this code has no specimen". Disambiguate with `LONG_COMMON_NAME`, `COMPONENT` and `SHORTNAME`, and say so when the user needs specimen type (then use the official LOINC distribution).
- `type=form` returns whole instruments only; a single question or an individual lab test never appears there. Use the plain search for those. Do not rely on any other `type` value: unknown values are silently ignored.
- Only `CNE` and `CWE` datatypes have answer lists; free-value types (`REAL`, `ST`) legitimately have none. "Code found, no answer list" differs from "code not found".
- `terms` is prefix and substring matching: retry with a shorter fragment on zero hits, and report `total_count` when it exceeds the rows returned.
- Shapes above come from the source tool contracts and were not re-run in this build.
