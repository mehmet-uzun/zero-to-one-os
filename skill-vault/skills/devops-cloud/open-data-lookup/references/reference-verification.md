# Reference verification mode

Checks whether cited references are real and accurately described, using independent
registries and indexes instead of trusting the citation at face value. Input: a single citation
or claim, a `.bib` file, or a pasted reference list. Covers journal articles, preprints, books
where indexed, and dataset or software DOIs.

A citation that looks well formed (plausible authors, a real journal, a DOI-shaped string) can
still be wrong in three different ways: the work does not exist (fabricated), it exists but the
citation misstates it (wrong year, venue or authors), or it exists and is cited correctly but has
since been retracted. Only a lookup distinguishes these; never judge a citation by how plausible
it reads.

## 1. Parse the input into entries

- **Single citation or claim** -> one entry.
- **`.bib` file** -> parse each `@type{key, field = {...}, ...}` block into a record. Missing
  fields are fine; note what was not stated.
- **Pasted list** (`[12] ...`, a References section) -> split on the list's own numbering or
  markers. Do not re-derive boundaries from prose.

For each entry extract whatever is present: DOI, arXiv ID, PMID, title, authors, year, venue.
A DOI is the strongest anchor. Strip trailing punctuation from DOIs first (a stray `.`, `)` or
`,` from the citation's formatting is a common false negative). If two entries share a DOI,
resolve it once and reuse the record.

## 2. Resolve each entry to an authoritative record

**DOI present:**

```bash
curl -s -H "Accept: application/json" "https://api.crossref.org/works/<url-encoded DOI>"
```

Crossref is the largest DOI registration agency, not the only one. Datasets, software and many
repository records (Zenodo, institutional archives) are registered with DataCite, so a Crossref
404 alone does not mean the DOI is fake:

```bash
curl -s "https://api.datacite.org/dois/<DOI>"
```

Classify a DOI as fabricated or mistyped only when both agencies fail. Then cross-check title,
authors and year against one more independent source (`https://api.openalex.org/works/doi:<DOI>`
or Semantic Scholar `paper/DOI:<DOI>`); registry metadata is sometimes sparse for older works.

**arXiv ID present:** `https://export.arxiv.org/api/query?id_list=<id>` piped through
`scripts/arxiv_atom.py`. Zero entries is "not found in arXiv"; an `Error` entry is a malformed
request. Do not construct a `10.48550/arXiv.<id>` DOI and treat a Crossref 404 on it as "not
found" (see `references/scholarly/arxiv.md`).

**No identifier (prose citation):** search by title, lead author and year in two independent
sources, for example Crossref `query.bibliographic` and PubMed or Europe PMC. Add a third source
that fits the field instead of defaulting to biomedical indexes:

| Citation looks like | Add |
|---|---|
| CS, ML, algorithms | arXiv, DBLP |
| Physics, high-energy, astronomy | INSPIRE-HEP, arXiv |
| Dataset, software, code | Zenodo, DataCite search |
| Biology or medicine preprint | Europe PMC with `SRC:"PPR"`; bioRxiv/medRxiv by DOI |
| Broad or hard to place | OpenAlex, Semantic Scholar, CORE, DOAJ |

**Keyword search is not an existence check.** These endpoints return their closest matches for
almost any query, including one built from a fully fabricated title. A hit counts only if you
judge that its title, authors and year match the claim. Once a DOI is found this way, resolve it
at the registration agency as above.

**Last resort, one general web search.** Books (ISBN, no DOI), technical reports, older or
unindexed proceedings can be real and invisible to every index. If the field-appropriate checks
all come up empty, run exactly one web search before concluding NOT FOUND. A web page alone is
not authoritative: if it is the only evidence, cap the verdict at AMBIGUOUS and say what was
found. A web search never overrides an index's retraction finding.

## 3. Check retraction and withdrawal status

A real, correctly cited work can still be unsafe to cite. Check whenever the record resolved:

- OpenAlex work record: `is_retracted`.
- Crossref: editorial notices that point at the DOI,
  `https://api.crossref.org/works?filter=updates:<DOI>`; read each item's `update-to[].type`
  (`retraction`, `correction`, `expression_of_concern` and similar). If the API rejects the
  filter it says so in the body; fall back to the other checks.
- The PMC OA Web Service `retracted` attribute is gone (service retired August 2026; `references/scholarly/pmc.md`). A Crossref `update-type:retraction` search can return the notice itself: inspect its `update-to` to see which DOI it affects before labelling a paper. Check the publisher record when the status is material.
- PubMed: `esearch.fcgi?db=pubmed&term=<PMID>[uid]+AND+retracted+publication[pt]` returns count
  1 for a retracted article.
- arXiv: a withdrawal notice in the abstract (`<summary>`) field; check it before treating a
  preprint as valid.

When no notice turns up, write "no notice found in the sources checked"; an empty answer from one index never establishes that a paper was not retracted.

Report retraction, expression of concern and correction prominently. Retraction is a
journal-article concept; for DataCite-only records (datasets, software) skip it and say so.

## 4. Compare stated fields with the record

- **Title**: fuzzy match, case- and punctuation-insensitive; a missing subtitle after a colon is
  not a mismatch, a different topic is.
- **Authors**: first-author surname at minimum; flag the full list if it was claimed and differs.
- **Year**: exact; allow one year of slack for online-first versus print dates and say when you
  used it.
- **Venue**: by name; abbreviations count ("PNAS" and its full title are the same venue).
- **DOI**: exact string match when both are present.
- **Version**: for preprints, record the version you checked (`v3`); if a published version
  exists, say so and prefer it for citation.

## 5. Classify each entry

| Verdict | Meaning |
|---|---|
| VERIFIED | Found; every stated field matches |
| MISMATCH | Found, but a stated field is wrong; name the field and the correct value |
| RETRACTED | Found and matches, but retracted or under an expression of concern |
| NOT FOUND | No plausible candidate across the field-appropriate sources plus the one web search; likely fabricated |
| AMBIGUOUS | Several candidates fit equally well, or only a web page supports it; say why |

## 6. Report

```
## References checked: N

| # | Citation (as given) | Verdict | Evidence |
|---|---|---|---|
| 1 | Author A et al. 2021, Journal X, doi:10.xxxx/abc | VERIFIED | Crossref: title, authors, year match; not retracted (OpenAlex is_retracted false) |
| 2 | Author B et al. 1998, Journal Y | RETRACTED | Real paper (Crossref); retraction notice dated 2010-02-06; do not cite as support |
| 3 | Author C & Author D 2023, "Title ..." | NOT FOUND | No candidate in Crossref, PubMed or Semantic Scholar matches title, author and year; one web search found nothing |
| 4 | Author E 2021, Journal Z, vol 12 | MISMATCH | Exists (PMID ...), but published in Journal W, not Journal Z; year correct |

Summary: X verified, Y mismatched, Z not found, W retracted, V ambiguous
```

Keep input order so the user can map results back to the original list. Add the provenance
block from `references/retrieval-contract.md` (endpoints, access date) below the table.

## Stop conditions

- About 4 structured calls per entry (registration agency, fallback agency, cross-check,
  retraction check), plus the single last-resort web search. Then classify NOT FOUND or
  AMBIGUOUS; do not hunt for one stubborn reference in a 40-entry file.
- A source errors (key, rate limit, 5xx): note it, use the remaining sources for that entry,
  and do not let one dead source stall the batch.
- Large batches (50+ entries): process all of them, say up front how many you are checking, and
  never skip silently; if you truncate, name what was skipped.

## Bibliography hygiene (when producing or cleaning a .bib)

- **Deterministic citation keys.** Use one scheme for every producer so the same work from
  Crossref, PubMed, OpenAlex or arXiv collapses to one entry:
  `<FirstAuthorSurname><Year><FirstTitleWord>`, where the title word is the first word of 4 or
  more letters, lowercased; ASCII-fold accents (Müller -> Muller) and keep only `[A-Za-z0-9]`.
  PubMed's comma-less `Surname AB` form puts the surname first; `Given Surname` puts it last.
  Fallbacks: `unknown`, `XXXX`, `paper`. Deduplicate on DOI first, key second.
- **Enrichment without invention.** An `@article` missing `volume`, `pages` or `doi` needs a look. Fill
  the gap from the publisher record, Crossref or OpenAlex first, then a web search, and log where each field came from.
  Distinguish missing from not applicable: an online-first article may have no volume or pages yet, some use an article number (use the style's article-number field), and some works have no DOI. Record the real publication state; never invent pages, volume or DOI. Log unresolved fields in the audit trail and add a rendered `note` only when the reader or the citation style needs it.
- **Metadata never enters a shell string.** Titles and author strings come from records a
  publisher controls; `$(...)`, backticks or quotes become shell syntax when pasted into a
  command. Pass values as argument lists; if a shell is unavoidable, single-quote every value and
  escape embedded quotes as `'\''`. Validate a citation key against `^[A-Za-z0-9]+$` before it is
  used in a path.
- **Fail hard on high-severity problems.** Missing required fields, malformed years, citations
  in the manuscript that are absent from the `.bib`, and NOT FOUND or RETRACTED entries are
  errors, not warnings; report them as blocking.
- **Single-source bias.** Search at least two indexes before building a reference list; one
  index's coverage gaps become the list's blind spots.
- **Preprints.** Before citing a preprint, check whether a published version exists and prefer
  it; if you cite the preprint, pin the version.

arXiv entry built from an `arxiv_atom.py` record:

```bibtex
@misc{Author2017attention,
  title         = {<title>},
  author        = {<Author A> and <Author B>},
  year          = {2017},
  eprint        = {1706.03762},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  url           = {https://arxiv.org/abs/1706.03762v7}
}
```

Keep the version suffix you actually read in `url` so the citation does not drift to a later,
possibly different version.

## When this mode is overkill

- The user only wants a work's own metadata, not verification of a citation: one lookup at the
  registration agency is enough.
- The user wants to know whether a claim is well supported by the literature, not whether a
  specific citation is accurate: that is a literature review or the claim-verifier agent.
