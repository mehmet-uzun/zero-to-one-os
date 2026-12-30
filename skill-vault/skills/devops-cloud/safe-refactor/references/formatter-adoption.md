# Gradual formatter adoption

Goal: bring a large repo under an auto-formatter without one giant reformatting diff. Formatting is a structural-only change, so it follows the refactor rules: its own commits, never mixed with behavior.

## Pattern

1. Keep an explicit adoption list (a JSON array of repo-relative file paths) that grows in small, reviewable batches. Only listed files are checked and written.
2. Optionally add a second list of runtime roots (directories). Files under those roots that git knows about (`git ls-files -z --cached --others --exclude-standard -- <roots>`) are adopted automatically; tests and other files stay opt-in through the explicit list. Validate root names against a strict directory-path pattern and reject duplicates.
3. Run the formatter in two modes through one script: `--check` (CI, exit 1 and list the files that need formatting) and `--write` (local).
4. Each time a batch is added: run `--write`, review the diff, commit it alone, then CI enforces `--check` on the grown list.

## Safety rules for the scope

- Every entry must be a repo-relative path: reject absolute paths, backslashes, `..` segments, non-strings, empty and duplicate entries.
- Resolve symlinks and require the real path to stay inside the repo and to be a regular file.
- Reject entries the formatter ignores or cannot infer a parser for, instead of silently skipping them.
- Validate the whole scope before writing a single file; a bad entry aborts with nothing written.
- Invoke git and the formatter with an argument list, never through a shell string built from file names.
- Do not run the formatter on generated or vendored code.

## Procedure

1. Pick the next batch (one directory or a few related files); add it to the list.
2. `--check` shows what will change. If the diff is large, split the batch.
3. `--write`, run tests and type check (they must be unchanged), commit as `format: adopt <batch>`.
4. Repeat; the allowlist only grows.

Reference implementation idea (Node, using the formatter's own API to resolve config and ignore files): read the list, union it with discovered runtime files, validate every entry, compute formatted output for all of them in memory, and write only in `--write` mode and only the files whose output differs.
