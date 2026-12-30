# Table-database adapter (REST)

Base pattern with credentials on stdin:
```bash
tbl_curl() { printf 'header = "Authorization: Bearer %s"\n' "$TABLE_API_TOKEN" | curl -sS -K - "$@"; }
tbl_curl "https://api.airtable.com/v0/meta/bases"                       # bases visible to the token
tbl_curl "https://api.airtable.com/v0/meta/bases/$BASE_ID/tables"       # schema
```
1. Confirm auth (HTTP 200 on the bases list). A 403 on one base only means the token's access list lacks that base.
2. Pull and cache the schema (field names, ids, select options) before any mutation. Prefer ids over names.
3. Resolve record ids with a filter formula first; never guess ids. URL-encode formulas: `python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=""))' "{Status}='Todo'"`.
4. Writes: at most 10 records per request; rate limit 5 requests per second per base (back off on 429).
5. Use PATCH (merge). PUT replaces the record and clears fields you omit.
6. Idempotent sync: `{"performUpsert": {"fieldsToMergeOn": ["Email"]}, "records": [...]}`.
7. Single-select values must already exist unless `"typecast": true`.
8. Bulk delete: echo the filter and record count, ask, then delete in groups of 10. Deletion cannot be undone through the API.
9. Pagination: 100 records per page; loop while the response has `offset`.
10. Empty fields are omitted from responses; check the schema before concluding a field is missing.
Read back created or changed records and compare.
