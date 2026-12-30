# IEEE citations

Use when the user targets an IEEE venue or asks for numeric citations.

## In-text

- Numbers in square brackets, assigned in order of first appearance in the text, not alphabetically: the first paper you cite is `[1]`, the next new one `[2]`.
- Several works: `[1], [3], [5]`; consecutive ranges: `[2]-[4]`.
- As a noun: "as shown in [1]"; with authors: "Doe et al. [1] introduced ...".
- Assign numbers while writing Executive Summary and Themes, then reuse them everywhere; Per-Paper Annotations follow reference-number order.

`<cite>` in the review skeleton becomes `[n]`.

## Reference entries

```
Journal article
[1] J. Doe, R. Roe, and E. Poe, "Title of the article in sentence case," Journal Abbrev., vol. 12, no. 3, pp. 45-67, 2023, doi: 10.1234/abcd.5678.

Conference paper
[2] J. Doe and R. Roe, "Title of the paper," in Proc. Conference Name, 2022, pp. 101-110, doi: 10.1234/conf.2022.12.

Preprint
[3] J. Doe, R. Roe, and E. Poe, "Title of the preprint," arXiv:2401.01234, 2024.

Record without DOI
[4] J. Doe and R. Roe, "Title of the article," Journal Name, vol. 8, no. 2, pp. 10-20, 2019. [Online]. Available: https://pubmed.ncbi.nlm.nih.gov/12345678/
```

Rules:
- Authors: initials before the surname (`J. Doe`); commas between authors; `and` before the last.
- More than 6 authors: first author followed by `et al.`.
- Title in double quotes, sentence case, no italics; comma inside the closing quote.
- Preprints: `arXiv:<bare id>` with no version suffix and no URL needed.
- Prefer `doi: ...` over a URL; add `[Online]. Available: <url>` only when there is no DOI.
- If a preprint has a published version with known venue metadata, cite the venue version.

## Checks

- [ ] Numbers follow first appearance in the text, with no gaps or duplicates.
- [ ] Every bracketed number has an entry, and every entry is cited.
- [ ] Authors are `I. Surname`.
- [ ] Titles are in double quotes, sentence case.
- [ ] arXiv items use `arXiv:<bare id>`.
- [ ] Per-Paper Annotations are ordered by reference number.
