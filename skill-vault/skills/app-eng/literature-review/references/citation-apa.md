# APA 7 citations

Default format when the user names none and is not targeting an IEEE venue.

## In-text

| Case | Parenthetical | Narrative |
|---|---|---|
| One author | (Doe, 2023) | Doe (2023) showed ... |
| Two authors | (Doe & Roe, 2023) | Doe and Roe (2023) ... |
| Three or more | (Doe et al., 2023) | Doe et al. (2023) ... (from the first citation on) |
| Several works | (Doe et al., 2023; Poe, 2021) | alphabetical, separated by semicolons |
| Same author and year | (Doe, 2023a, 2023b) | add a, b in reference-list order |

`<cite>` in the review skeleton becomes the parenthetical form.

## Reference entries

```
Journal article
Doe, J., Roe, R., & Poe, E. (2023). Title of the article in sentence case. Journal Name in Title Case, 12(3), 45-67. https://doi.org/10.1234/abcd.5678

Conference paper
Doe, J., & Roe, R. (2022). Title of the paper. In Proceedings of the Conference Name (pp. 101-110). Publisher. https://doi.org/10.1234/conf.2022.12

Preprint (arXiv, bioRxiv, SSRN and similar)
Doe, J., Roe, R., & Poe, E. (2024). Title of the preprint [Preprint]. arXiv. https://arxiv.org/abs/2401.01234

Record without DOI (PubMed only)
Doe, J., & Roe, R. (2019). Title of the article. Journal Name, 8(2), 10-20. https://pubmed.ncbi.nlm.nih.gov/12345678/
```

Rules:
- Authors: `Surname, I. I.`; commas between authors; `&` before the last one.
- Up to 20 authors: list all. 21 or more: first 19, then `...`, then the final author.
- Year in parentheses after the authors; use `(n.d.)` only when no date exists anywhere.
- Article titles in sentence case (first word, first word after a colon, and proper nouns capitalized). Journal names in title case; italicize journal name and volume in typeset output, leave plain in Markdown.
- Prefer the DOI as `https://doi.org/...`. Use the landing-page URL (abstract page, not the PDF) only when there is no DOI.
- If a preprint has since been published in a journal and you have that metadata, cite the journal version and say so.

## Sorting

Alphabetical by first author surname, then year, then title.

## Checks

- [ ] Every in-text citation has exactly one matching entry, and every entry is cited.
- [ ] Authors are `Surname, I.`, not `Given Surname`.
- [ ] Titles are sentence case; preprints carry `[Preprint]` and the server name.
- [ ] Every entry ends with a DOI URL or, failing that, a stable landing URL from this session.
- [ ] Same-author same-year works are disambiguated with a, b.
- [ ] The list is alphabetized.
