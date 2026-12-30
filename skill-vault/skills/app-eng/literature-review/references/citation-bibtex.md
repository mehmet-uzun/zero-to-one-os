# BibTeX citations

Use when the user mentions BibTeX, LaTeX or wants machine-readable references.

## In-text

Write `\cite{key}` verbatim in the Markdown prose; several works as `\cite{key1,key2}`. `<cite>` in the review skeleton becomes `\cite{key}`. Emit the entries in one fenced `bibtex` block under a "BibTeX Bibliography" heading in place of References, so the user can paste it into a `.bib` file.

## Entry type

| Source | Entry type | Required fields |
|---|---|---|
| Journal article | `@article` | author, title, journal, year; add volume, number, pages, doi |
| Conference paper | `@inproceedings` | author, title, booktitle, year; add pages, doi |
| Preprint (arXiv) | `@misc` | author, title, year, eprint, archivePrefix, primaryClass, url |
| Other preprint servers, reports | `@misc` | author, title, year, howpublished or url, note = {Preprint} |

A preprint is never `@article` with `journal = {arXiv}`; switch to `@article` or `@inproceedings` only when you have the published venue metadata.

```bibtex
@article{doe2023title,
  author  = {Doe, Jane and Roe, Richard and Poe, Edgar},
  title   = {Title of the Article},
  journal = {Journal Name},
  year    = {2023},
  volume  = {12},
  number  = {3},
  pages   = {45--67},
  doi     = {10.1234/abcd.5678}
}

@misc{roe2024title,
  author        = {Roe, Richard and Doe, Jane},
  title         = {Title of the Preprint},
  year          = {2024},
  eprint        = {2401.01234},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  url           = {https://arxiv.org/abs/2401.01234}
}
```

## Field rules

- Cite key: `<first author surname><year><first significant title word>`, lowercase, no punctuation; add a, b on collisions. Keys are unique.
- `author`: `Surname, Given and Surname, Given`, joined by the literal word `and`, never commas.
- Special characters: escape or brace-wrap them (`{\L}`, `{\'e}`, `{\"u}`), or wrap the whole name in braces.
- `title`: protect acronyms and proper nouns with inner braces: `{{RNA}} secondary structure`.
- `eprint`: bare arXiv id without `arXiv:` prefix and without version suffix; `primaryClass` is the first listed category.
- `doi`: bare DOI without the `https://doi.org/` prefix.
- Page ranges use `--`.

## Checks

- [ ] Entry types match the table; no preprint is an `@article`.
- [ ] Keys are unique and follow the pattern.
- [ ] `author` uses ` and ` separators.
- [ ] Every `\cite{}` key has an entry, and every entry is cited.
- [ ] The bibliography is a single fenced `bibtex` block.
