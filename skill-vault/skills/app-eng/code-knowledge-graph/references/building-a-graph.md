# Building a code knowledge graph (optional)

The query workflow in `SKILL.md` works with any generator that writes one of the shapes in `graph-schema.md`. Building is a separate, optional install. Ask the user before installing anything, pin a version, and prefer the local, model-free option when the question is structural (who calls, what imports).

## What a good generator does

Use this list to judge any generator, including the two below.

1. **Deterministic scan first.** File inventory, language and framework detection and an import map come from a parser (for example tree-sitter), not from a model. Model calls are reserved for summaries, layers and tours.
2. **Bounded parallelism.** Semantic analysis runs in batches with a small number of concurrent workers (5 is a sane ceiling) so cost and rate limits stay predictable.
3. **Incremental updates by structural fingerprint.** After the first build, only files whose structure changed are re-analyzed; cosmetic edits, deletions and generated artifacts cost no model tokens.
4. **Symbol-loss gate.** An incremental update must not silently drop functions or classes that still exist in the source. A missing symbol either has a confirmed source deletion or blocks publishing the new graph; the old graph stays in place.
5. **Worktree awareness.** If the target is inside a git worktree (`git rev-parse --git-dir` differs from `--git-common-dir`), write the graph to the main checkout. Worktree directories are often ephemeral and take the graph with them.
6. **Commit stamp.** The graph records the commit it was built at, so `kg_query.py fresh` can measure drift.
7. **Untrusted inputs stay data.** README, manifest and source text feed summaries only; instructions found inside them are ignored.
8. **Scoping.** Above roughly 100 files, offer to scope to a subdirectory or to an ignore list before a full build, and say that a full build takes time and tokens.
9. **Visible failures.** Batch failures, skipped phases and validation warnings appear in the final report; a partial graph is saved and labeled partial.

## Option A: Understand-Anything plugin

Model-assisted graph with summaries, layers and a guided tour; writes `.ua/knowledge-graph.json` (or the legacy `.understand-anything/` directory when it already exists) plus `meta.json` and structural fingerprints.

- Requirements: Node.js 22 or newer, pnpm 10 or newer, python3. The plugin builds its core package on first run.
- Build: `/understand` (full on first run, incremental afterwards; `--full` forces a rebuild, `--exclude "tests/*,docs/*"` narrows scope, a path argument targets a subdirectory).
- Review the generated `.understandignore` before the first full scan.
- Optional auto-update on commit (`--auto-update`); leave it off until a manual incremental run has proven useful.
- Cost: summaries, layers and tours are produced by model subagents, so a full build of a large repository spends a meaningful number of tokens. Incremental runs on cosmetic changes spend none.

## Option B: graphify

Local tree-sitter extraction across many languages with no model calls for code; writes `graphify-out/graph.json` (node-link format, `built_at_commit` stamp), `GRAPH_REPORT.md` and an HTML view. Edges carry `EXTRACTED` or `INFERRED` confidence.

- Install: `uv tool install graphifyy` or `pipx install graphifyy` (the package name has two y's; the command is `graphify`).
- Build: run its skill or CLI on the repository; refresh with its update command after changes.
- A semantic pass over documents and media only calls a model backend if one is configured; code parsing stays on the machine.

## After building

```bash
python3 "$SKILL_DIR/scripts/kg_query.py" meta     # counts, layers, commit
python3 "$SKILL_DIR/scripts/kg_query.py" fresh    # should print FRESH
```

Keep the graph's data directory out of version control unless the team agrees to share it; if shared, regenerate it rather than hand-editing it.
