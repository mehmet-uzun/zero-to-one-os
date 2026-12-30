# Citation integrity and reference formatting

Formatting cannot repair an unverified reference, and a reference written from memory is
a fabrication risk even when it looks right. Every entry in a bibliography comes from a
fetched or opened record, never from recall.

## Rule

```text
IF you cannot fetch AND verify a citation:
    mark it [CITATION NEEDED: <what is missing>] or \cite{PLACEHOLDER_<key>}
    list it for the user
    never write a plausible-looking reference instead
```

| Situation | Action |
|---|---|
| Record fetched by identifier, found in a second independent source, claim confirmed in the opened text | Use it; register an `E` ID with locator and verifier |
| Record fetched, no DOI (for example a preprint with only an arXiv ID) | Use the native index entry; still confirm in a second source |
| Work exists but no structured record can be fetched | Build the entry by hand from the opened source only; mark the manifest entry unverified until a human checks it |
| Unsure whether the work exists | `[CITATION NEEDED]` and tell the user |
| "I think there is a paper about X" | Do not cite. Search first, or leave a placeholder |

## Adding a citation (fetch flow)

Network lookups send only identifiers or titles. Never send manuscript text, reviewer
material, or restricted data to an index (see `authorship_ai_confidentiality.md`). If the
confidentiality boundary forbids network use, ask the user to run the lookups or to
supply exported records.

1. **Search** for candidates with a scholarly index. For detailed endpoints, rate limits,
   and failure modes use the `open-data-lookup` library method (reference verification
   mode). Keyless endpoints are enough for this flow.
2. **Confirm existence in two independent sources.** For a DOI, the registration agency
   record plus one index:

   ```bash
   curl -s "https://api.crossref.org/works/<DOI>"          # journal articles, most DOIs
   curl -s "https://api.datacite.org/dois/<DOI>"            # datasets, software, repositories
   curl -s "https://api.openalex.org/works/doi:<DOI>"       # independent cross-check
   curl -s "https://export.arxiv.org/api/query?id_list=<ID>" # arXiv preprints
   ```

   A 404 from one agency is not proof of fabrication: datasets and software often use a
   different registration agency. Classify a DOI as wrong only when every relevant agency
   fails.
3. **Retrieve the bibliographic entry programmatically**, for example BibTeX by DOI
   content negotiation:

   ```bash
   curl -sL -H "Accept: application/x-bibtex" "https://doi.org/<DOI>"
   ```

4. **Confirm the claim in the source.** Open the work (not only its abstract) and record
   the locator. A title match does not mean the paper says what you attribute to it.
5. **Register it** as an `E` record in `source_manifest.json` with
   `verification.status: "unverified"` until an accountable human has opened it.
6. **If any step fails**, insert a placeholder and report it. Do not continue searching
   for a "close enough" substitute.

Tell the user explicitly, with one line per item:

```text
I could not verify these citations and left placeholders:
- [CITATION NEEDED: claim about X in Discussion, line 42]: no record found in two indexes
- PLACEHOLDER_key2023: a similar title exists but authors and year differ
Verify or remove them before submission.
```

`scripts/lint_manuscript.py` fails on `[CITATION NEEDED ...]`, `[PLACEHOLDER ...]`, and
`PLACEHOLDER_...` markers, so they cannot ship silently. In LaTeX sources, also run
`grep -n "PLACEHOLDER_" *.tex *.bib`.

## Verification before style

For every cited source:

1. Open the source or authoritative bibliographic record.
2. Confirm the cited proposition at a precise locator.
3. Confirm authors or organization, title, publication state, venue, year, and version.
4. Copy identifiers exactly from the verified record.
5. Record corrections, retractions, expressions of concern, updates, and preprint status.
6. Assign an evidence ID and a human verification record.

Do not cite a source that was not read for the proposition. Do not copy a DOI, PMID,
quotation, or reference from generated text, a search snippet, or another article
without verification. Authors are responsible for reference accuracy, and AI-generated
material is not a primary source [SW-S01].

## Quotations and paraphrases

- Verify every quotation character for character and record a stable locator.
- Preserve context, qualifications, and negation.
- Mark changes, omissions, or translations according to venue policy.
- Paraphrase from understanding, not by superficial word substitution.
- Obtain permissions where copyright or license terms require them.
- For personal communications or unpublished information, obtain the required permission
  and follow current journal policy [SW-S01].

## Source choice

Prefer the original source for a reported method, dataset, result, policy, or guideline.
Use a review for synthesis only when it supports the synthesized claim. Clearly identify
preprints and other non-peer-reviewed versions. Check that a later correction or
published version does not supersede the cited record; update "under review" citations
to the published version before resubmission.

Do not use citation counts, venue prestige, recency, or a target share of recent
references as a substitute for relevance and evidentiary fit.

## Identifiers

`scripts/check_references.py` validates syntax and duplicates only. It does not resolve
identifiers and cannot establish that an identifier belongs to the recorded work.

Local checks: DOI, PMID, PMCID, ISBN checksum, HTTP or HTTPS URL shape, duplicate
normalized titles and identifiers. After the local check, a human compares each
identifier with the opened source.

## Bibliography management

- Use one consistent citation key format, for example `author_year_firstword`
  (`smith_2021_sparse`).
- BibLaTeX with Biber handles Unicode and extra entry types (`@online`, `@dataset`)
  better than classic BibTeX; use what the venue template requires.
- Check entry types (`@inproceedings` versus `@article`), complete author lists, venue,
  and year against the fetched record.
- Escape special characters correctly (`{\"u}`) or keep the file UTF-8 with a Unicode
  backend.
- For blind review, remove self-citations that reveal identity in the way the venue
  requires.

## Style guides

For biomedical references, use NLM *Citing Medicine* and its sample references for the
relevant source type [SW-S20, SW-S21]. The current target journal's instructions override
generic examples.

For APA, AMA, Chicago, IEEE, ACS, Vancouver-derived, or publisher-specific styles:

- use the current official manual or journal style;
- render from verified structured metadata;
- check author truncation, title case, journal abbreviation, version, date, locator, and
  identifier rules;
- inspect the rendered list manually after conversion.

Do not invent a complete-looking example reference. Templates use explicit fields or
evidence IDs until verified metadata exists.

## Citation audit

Before submission:

- every factual or numeric claim maps to verified evidence IDs;
- each in-text citation maps to a source-manifest record;
- every reference-list entry is cited unless the venue explicitly permits a bibliography;
- citation ordering and repeated-citation behavior match the target style;
- reused figures, tables, datasets, software, protocols, and standards are attributed;
- direct quotations have locators and permissions where needed;
- duplicate and malformed identifiers are resolved;
- no retracted or corrected status is concealed;
- no placeholder marker remains.

```bash
python3 scripts/audit_claims.py manuscript.md claims.csv source_manifest.json
python3 scripts/check_references.py source_manifest.json
python3 scripts/lint_manuscript.py manuscript.md --manifest manuscript_manifest.json
```
