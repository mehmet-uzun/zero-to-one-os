# OpenAlex API

OpenAlex is a comprehensive index of 250M+ scholarly works, authors, institutions, sources, and topics. It's the broadest multidisciplinary database in this skill.

## Base URL

```
https://api.openalex.org
```

## Authentication

- **API key recommended.** Create one in the OpenAlex account settings (https://openalex.org/settings/api); the key draws on that account's budget, whose size and cost depend on the plan.
- Pass as: `?api_key=YOUR_KEY` or an `Authorization: Bearer` header (preferred; query strings are logged)
- `mailto=you@example.com` is an optional contact identifier only; it is not a promise of a faster quota ("polite pool") and the documented account budget governs limits.

## Rate Limits

- **100 requests/second** max
- Usage-based pricing with $1/day free allowance
- Single entity lookups by ID/DOI are free (unlimited)
- List + filter queries: ~$0.0001 each (~10,000/day free)
- Search queries: ~$0.001 each (~1,000/day free)

## Key Endpoints

### 1. Get a single work

```
GET /works/{id}
```

Accepts multiple ID formats:
```
/works/W2741809807                              (OpenAlex ID)
/works/doi:10.7717/peerj.4375                  (DOI)
/works/pmid:29456894                            (PMID)
/works/https://doi.org/10.7717/peerj.4375      (full DOI URL)
```

### 2. Search works

```
GET /works?search={query}&per_page={n}&page={n}
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `search` | -- | Full-text search (title, abstract, fulltext). Supports boolean: `AND`, `OR`, `NOT` (uppercase) |
| `search.exact` | -- | No stemming |
| `search.semantic` | -- | AI embedding search (beta, 1 req/s, max 50 results) |
| `filter` | -- | Comma-separated `field:value` pairs |
| `sort` | relevance | `cited_by_count:desc`, `publication_date:desc`, `relevance_score:desc` |
| `per_page` | 25 | Results per page (documented max 100 here; older docs and clients use 200. Read `meta.per_page` from the response and step by what was returned) |
| `page` | 1 | Page number (max `page * per_page` = 10,000) |
| `cursor` | -- | Use `*` for first page of deep pagination |
| `select` | -- | Comma-separated fields to return |
| `group_by` | -- | Aggregate by field |

**Advanced search:** Supports wildcards (`machin*`), fuzzy (`machin~1`), proximity (`"climate change"~5`), boolean grouping.

**Example:**
```
https://api.openalex.org/works?search=CRISPR+gene+therapy&filter=from_publication_date:2023-01-01&sort=cited_by_count:desc&per_page=10
```

### 3. Filter works

```
GET /works?filter={filters}
```

Key filter fields:
| Filter | Example | Description |
|--------|---------|-------------|
| `from_publication_date` | `2023-01-01` | Published after date |
| `to_publication_date` | `2024-12-31` | Published before date |
| `publication_year` | `2024` | Exact year |
| `type` | `article` | Work type |
| `cited_by_count` | `>100` | Citation threshold |
| `is_oa` | `true` | Open access only |
| `has_abstract` | `true` | Has abstract |
| `authorships.author.id` | `A5048491430` | By author ID |
| `primary_location.source.id` | `S137773608` | By journal/source |
| `institutions.country_code` | `us` | By country |
| `concepts.id` | `C41008148` | By concept/topic |
| `doi` | `10.1038/nature12373` | By DOI |

**Operators:** `>`, `<`, `!` (negation), `|` (OR within filter)

**Example:**
```
https://api.openalex.org/works?filter=from_publication_date:2024-01-01,type:article,is_oa:true,cited_by_count:>50
```

### 4. Other entities

```
GET /authors?search={name}
GET /authors/{id}
GET /sources?search={name}          (journals, repositories)
GET /sources/{id}
GET /institutions?search={name}
GET /institutions/{id}
GET /topics/{id}
```

Authors and institutions accept similar filter/sort/pagination parameters.

### 5. Cursor pagination (for >10,000 results)

```
GET /works?filter=publication_year:2024&cursor=*&per_page=100
```

Response includes `meta.next_cursor`. Pass it as `cursor={value}` in the next request. Stop when `next_cursor` is null.

## Response Format

### Work object (key fields)

```json
{
  "id": "https://openalex.org/W2741809807",
  "doi": "https://doi.org/10.7717/peerj.4375",
  "title": "The state of OA",
  "publication_year": 2018,
  "publication_date": "2018-02-13",
  "type": "article",
  "language": "en",
  "is_retracted": false,
  "cited_by_count": 1169,
  "open_access": {
    "is_oa": true,
    "oa_status": "gold",
    "oa_url": "https://doi.org/10.7717/peerj.4375"
  },
  "authorships": [{
    "author": {"id": "https://openalex.org/A5048491430", "display_name": "A. Author"},
    "institutions": [{"display_name": "Example University"}]
  }],
  "primary_location": {
    "source": {"display_name": "PeerJ", "issn_l": "2167-8359"}
  },
  "abstract_inverted_index": {"Despite": [0], "growing": [1], "interest": [2], ...},
  "referenced_works": ["https://openalex.org/W123...", ...],
  "ids": {"openalex": "...", "doi": "...", "pmid": "..."}
}
```

### Abstract inverted index

Abstracts are stored as `{word: [positions]}`, never as a string. Do not hand-roll the
inversion: the naive `{position: word}` map silently drops every token that shares a position,
and real payloads contain such collisions. Use the bundled script, which keeps all tokens and
reports gaps:

```bash
curl -s "https://api.openalex.org/works/doi:10.7717/peerj.4375" | python3 scripts/openalex_abstract.py -
```

A missing `abstract_inverted_index` means either OpenAlex has no abstract for the work or the
field was excluded by `select=`; re-request without `select` to tell which.

### List response

```json
{
  "meta": {"count": 3771834, "page": 1, "per_page": 10},
  "results": [...]
}
```

## Error Format

HTTP 403 for invalid API key, 429 for rate limit exceeded. Error responses include a message field.

## Query patterns

- **Name to ID first, then filter by ID.** Never filter works by an author, institution or
  source *name*; names are ambiguous and filters expect IDs. Search the entity
  (`/authors?search=...`, `/institutions?search=...`), read `display_name`, affiliations and
  counts to pick the right one, then filter works by its ID
  (`filter=authorships.author.id:A...`). External IDs work directly:
  `/authors/https://orcid.org/{orcid}`, `/institutions/https://ror.org/{ror}`,
  `/sources/issn:{issn}`.
- **Batch lookups.** Join up to 50 IDs with `|` in one filter
  (`filter=doi:10.x/a|10.x/b`) instead of one request per ID.
- **Distributions and trends with `group_by`.** `GET /works?filter=...&group_by=publication_year`
  returns counts per key without paging through records; use it for "how many per year / per
  topic / per country" questions. Group counts are aggregates, so report them as such.
- **Reproducible samples.** `GET /works?filter=...&sample=100&seed=42` returns a seeded random
  sample; record the seed. Random page numbers are not a random sample.
- **Smaller payloads.** `select=id,doi,title,publication_year,cited_by_count` cuts response size;
  remember that `select` also hides fields such as `abstract_inverted_index`.
- **OR and AND inside one attribute.** `|` is OR (`I1|I2`), `+` is AND within the same attribute
  (`I1+I2`, works with authors from both), `!` negates (`type:!paratext`).
- **Citing works.** A work's `cited_by_api_url` is the filter (`cites:W...`) to page through works
  that cite it; walk it with `scripts/paginate.py --api openalex --query 'filter=cites:W...'`.

