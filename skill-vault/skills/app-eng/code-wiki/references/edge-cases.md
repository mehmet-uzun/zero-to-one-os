# Code wiki: checks and edge cases

## What `wiki_check.py check` verifies

| Check | Rule | Kind in output |
|---|---|---|
| Header | Every non-structural page has `Status`; `Current` pages also `Fingerprint` and `Monitored`; other statuses need `Reason` | `header` |
| Fingerprint | `git:<hex>` only; resolved with `git rev-parse --verify --end-of-options <id>^{commit}`; a value that is not hex, or a commit missing from history, is a problem | `fingerprint` |
| Drift | Files matching `Monitored` that differ between the fingerprint and the working tree, plus untracked files there | `drift` |
| Stale claim | A reference to a file in the drift set: confirm, revise or retract it | `stale-claim` |
| Reference | Cited file exists, line range inside the file, `#symbol` occurs in the file, relative links stay inside the wiki or the repository | `reference` |
| Grounding | In a sentence, list item or table row that cites a source, every number and every quotation of 8+ characters appears verbatim in the cited lines (or the whole file for a file or symbol reference) | `grounding` |
| Citation | With `--require-citations`, a number or quotation in a sentence with no citation | `citation` |
| Index | `index.md` exists and names every page's relative path | `index` |
| Format | Balanced code fences; no Mermaid `%%{init}%%` block | `format` |
| Codemap budget | Files under `codemap/` or `CODEMAPS/` stay under about 1000 tokens (characters / 4) | `budget` |

What it deliberately does not check: whether prose is true beyond the cited numbers and quotes (read the cited lines for that), headings, fenced code, numbers inside inline code, link labels and paths. Reformatted figures (`1,000` versus `1000`) fail on purpose: copy the source's form. Quoted phrases shorter than eight characters are not treated as claims.

A reference is recognised in inline code as `path:N`, `path:N-M` or `path#symbol`, where the path contains `/`, ends in a known source or config extension, or starts with `./`. `localhost:8080` and `example.com:443` are therefore ignored, and root-level files without an extension are cited as `./Makefile:12` or `./Dockerfile:3`.

## Batching

Pages are grouped by fingerprint, so a wiki with 40 pages and 2 fingerprints costs 2 `git diff --name-only` calls plus one `git ls-files --others`. For a hand check of one fingerprint:

```bash
git rev-parse --verify --end-of-options "5b237fa1c0de^{commit}"
git diff --stat 5b237fa1c0de -- src/auth/ src/middleware/session.ts
```

Empty output means the page still describes the code it was written against.

## Edge cases

- **Uncommitted changes while writing.** The fingerprint is a commit; edits not yet committed in monitored paths show as drift until the page is re-stamped after the commit. Say so in the report instead of inventing a fingerprint.
- **Renamed or deleted monitored files.** The diff reports them, which is correct: the page describes something that moved. Rewrite with the new paths in `Monitored`, or archive the page.
- **History rewritten or shallow clone.** A fingerprint missing from history counts as a problem; recompile and stamp a fresh fingerprint. With `git clone --depth 50`, older fingerprints may be unreachable: deepen the clone or rebuild.
- **Monorepo.** List the project's own paths in `Monitored`; commits that touch only sibling projects then never mark the page stale. A different `HEAD` alone is not drift.
- **Wiki outside the repository** (the default). References use repo-relative inline code, not relative links; run the check with `--repo <root>`. The doc-drift-hook only sees wikis inside the repository or listed in `.claude/doc-watch.json` under `wiki_dirs`.
- **Remote repository.** Clone to a temp directory, write links as `https://<host>/<owner>/<repo>/blob/<full sha>/<path>#L20-L48` so they survive later commits; the inline-code references still let the check run against the clone.
- **Binary or external sources** (PDF design notes, web pages). Keep a text extraction or a dated snapshot next to the wiki and cite that file under `Raw:`; a live URL is not immutable evidence.
- **Generated code, vendored code, tests.** Not product code: do not give them system pages. Tests are cited as evidence for behaviour, not documented as modules.
- **Very large repositories.** Bound the first pass (depth 3 scan, 8-10 pages, ranged reads). For an exhaustive request, count source files first and give the user the cost estimate before starting.

## Pre-commit and CI gate

```bash
#!/bin/sh
# .git/hooks/pre-commit (or a CI step on pull requests)
python3 tools/wiki_check.py check --wiki docs/wiki --strict || {
  echo "wiki check failed: fix the claim, the reference or the fingerprint before committing" >&2
  exit 1
}
```

Copy `wiki_check.py` into the repository (for example `tools/`) for CI use; skills folders are not on CI runners. When the guards plugin is installed, `doc-drift-hook.py check --strict` covers fingerprint, drift and verbatim grounding for `Current` wiki pages plus `.claude/doc-watch.json` and `AUTO-GENERATED` mappings; header status, index coverage, broken wiki links, fence balance and codemap budget stay with `wiki_check.py`, so a wiki gate runs `wiki_check.py`.
