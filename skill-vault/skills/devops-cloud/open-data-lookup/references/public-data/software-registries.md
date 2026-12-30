# Software, API and training registries ("is there already a tool for this?")

Check what exists before writing analysis code, choosing a pipeline or wrapping an API by hand. Principle: take the existence or absence of a tool, package or API from a live registry, never from memory.

## Which registry

| Question | Registry |
|---|---|
| What bioinformatics software or database does task X? | bio.tools |
| Is there a biomedical REST API for Y, and what is its base URL and endpoint list? | SmartAPI |
| Is there a tutorial, course or training event on Z? | ELIXIR TeSS |
| Which R package does computational-biology analysis W? | Bioconductor via R-universe |
| What does R package P do, which version, which dependencies, what history? | CRAN via crandb |

Try Bioconductor first for something that sounds computational-biology specific; fall back to CRAN for general statistics, visualization or data wrangling (for example `survival` lives on CRAN).

## Auth
None for all five.

## bio.tools (ELIXIR, 30,000+ tools, services, databases)

```
GET https://bio.tools/api/t/?q=RNA-seq&format=json&page=1
GET https://bio.tools/api/t/blast/?format=json
GET https://bio.tools/api/t/?topic="Genomics"&format=json
GET https://bio.tools/api/t/?operation="Variant calling"&format=json
GET https://bio.tools/api/t/?toolType="Database portal"&q=...&format=json
```
Text search (`q`) is relevance ranked; the `topic`, `operation` and `toolType` filters return the exact EDAM set but not in relevance order, so do not read the first hits of a filter as "the best tools". Combine them: read the count from a filter, then rank with a text query. Multi-word EDAM terms are quoted exact phrases (`operation="Variant calling"` matches far fewer tools than a loose match). Check `count` and page beyond the first result.

## SmartAPI (about 270 OpenAPI-described biomedical APIs)

```
GET https://smart-api.info/api/query?q=biothings&size=10
GET https://smart-api.info/api/metadata/<api_id>
```
`q` accepts field-scoped Lucene (`tags.name:translator`). The metadata record gives base URLs (production, test, CI variants), the endpoint list and the contact. Use it to find an API nobody has wrapped yet, or to resolve an API named in a paper's methods to its current base URL. Before sending data to a third-party API found this way, say what leaves the machine and ask first.

## ELIXIR TeSS (training materials and events)

```
GET https://tess.elixir-europe.org/materials.json?q=RNA-seq&page_size=10
GET https://tess.elixir-europe.org/events.json?q=bioinformatics
```
Further filters: `scientific_topics` (EDAM), `target_audience`, `difficulty_level`, `licence`. An empty list is a real "nothing listed for that exact term": retry with a broader query before calling the service down.

## Bioconductor (R-universe) and CRAN (crandb)

```
GET https://bioc.r-universe.dev/api/search?q=differential+expression&limit=10
GET https://bioc.r-universe.dev/api/packages/DESeq2
GET https://crandb.r-pkg.org/ggplot2
GET https://crandb.r-pkg.org/ggplot2/all
```
Package names are exact and case sensitive. The crandb `/all` record is the full version history with each version's metadata snapshot.

## Failure modes

- Parameter spellings differ between registries (`toolType` camelCase on bio.tools). Check each endpoint rather than assuming a shared convention.
- A shared top hit across different bio.tools filters is not a bug; the counts differ.
- Shapes above come from the source tool contracts and were not re-run in this build.
